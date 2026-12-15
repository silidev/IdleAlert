"""Locale-independent CPU and PhysicalDisk IO samplers for Windows."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_PDH_FMT_DOUBLE = 0x00000200
_ERROR_SUCCESS = 0
_DISK_IDLE_COUNTER = r"\PhysicalDisk(_Total)\% Idle Time"


class _FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", wintypes.DWORD),
        ("dwHighDateTime", wintypes.DWORD),
    ]

    def to_int(self) -> int:
        return (self.dwHighDateTime << 32) | self.dwLowDateTime


class _PDH_FMT_COUNTERVALUE(ctypes.Structure):
    class _Union(ctypes.Union):
        _fields_ = [
            ("longValue", ctypes.c_long),
            ("doubleValue", ctypes.c_double),
            ("largeValue", ctypes.c_longlong),
        ]

    _fields_ = [("CStatus", wintypes.DWORD), ("union", _Union)]


_kernel32 = ctypes.windll.kernel32
_pdh = ctypes.windll.pdh

_kernel32.GetSystemTimes.argtypes = [
    ctypes.POINTER(_FILETIME),
    ctypes.POINTER(_FILETIME),
    ctypes.POINTER(_FILETIME),
]
_kernel32.GetSystemTimes.restype = wintypes.BOOL

_pdh.PdhOpenQueryW.argtypes = [wintypes.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(wintypes.HANDLE)]
_pdh.PdhOpenQueryW.restype = wintypes.LONG
_pdh.PdhAddEnglishCounterW.argtypes = [
    wintypes.HANDLE,
    wintypes.LPCWSTR,
    ctypes.c_size_t,
    ctypes.POINTER(wintypes.HANDLE),
]
_pdh.PdhAddEnglishCounterW.restype = wintypes.LONG
_pdh.PdhCollectQueryData.argtypes = [wintypes.HANDLE]
_pdh.PdhCollectQueryData.restype = wintypes.LONG
_pdh.PdhGetFormattedCounterValue.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(_PDH_FMT_COUNTERVALUE),
]
_pdh.PdhGetFormattedCounterValue.restype = wintypes.LONG
_pdh.PdhCloseQuery.argtypes = [wintypes.HANDLE]
_pdh.PdhCloseQuery.restype = wintypes.LONG


def compute_cpu_percent(
    previous: tuple[int, int, int],
    current: tuple[int, int, int],
) -> float:
    """Compute CPU busy percentage from two (idle, kernel, user) FILETIME tuples."""
    idle_delta = current[0] - previous[0]
    kernel_delta = current[1] - previous[1]
    user_delta = current[2] - previous[2]
    total_delta = kernel_delta + user_delta
    if total_delta <= 0:
        return 0.0
    busy = 100.0 * (1.0 - (idle_delta / total_delta))
    return max(0.0, min(100.0, busy))


def _read_system_times() -> tuple[int, int, int]:
    idle = _FILETIME()
    kernel = _FILETIME()
    user = _FILETIME()
    if not _kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise OSError("GetSystemTimes failed")
    return (idle.to_int(), kernel.to_int(), user.to_int())


class CpuSampler:
    """Samples overall CPU utilization using GetSystemTimes."""

    def __init__(self) -> None:
        self._previous: tuple[int, int, int] = _read_system_times()

    def sample(self) -> float:
        """Return CPU utilization percentage (0.0 to 100.0) since last sample."""
        current = _read_system_times()
        pct = compute_cpu_percent(self._previous, current)
        self._previous = current
        return pct


class DiskSampler:
    """Samples total PhysicalDisk active percentage via PDH English counters."""

    def __init__(self) -> None:
        self._query = wintypes.HANDLE()
        self._counter = wintypes.HANDLE()
        if _pdh.PdhOpenQueryW(None, 0, ctypes.byref(self._query)) != _ERROR_SUCCESS:
            raise OSError("PdhOpenQueryW failed")
        if (
            _pdh.PdhAddEnglishCounterW(
                self._query, _DISK_IDLE_COUNTER, 0, ctypes.byref(self._counter)
            )
            != _ERROR_SUCCESS
        ):
            _pdh.PdhCloseQuery(self._query)
            raise OSError("PdhAddEnglishCounterW failed")
        _pdh.PdhCollectQueryData(self._query)

    def sample(self) -> float:
        """Return PhysicalDisk(_Total) active percentage (0.0 to 100.0)."""
        if not self._query or _pdh.PdhCollectQueryData(self._query) != _ERROR_SUCCESS:
            return 0.0
        val = _PDH_FMT_COUNTERVALUE()
        if (
            _pdh.PdhGetFormattedCounterValue(
                self._counter, _PDH_FMT_DOUBLE, None, ctypes.byref(val)
            )
            != _ERROR_SUCCESS
        ):
            return 0.0
        return max(0.0, min(100.0, 100.0 - val.union.doubleValue))

    def close(self) -> None:
        """Release the PDH query handle."""
        if self._query:
            _pdh.PdhCloseQuery(self._query)
            self._query = wintypes.HANDLE()


class SystemMetricsSampler:
    """Combines CPU and Disk IO samplers."""

    def __init__(self) -> None:
        self._cpu = CpuSampler()
        self._disk = DiskSampler()

    def sample(self) -> tuple[float, float]:
        """Return (cpu_percent, disk_percent)."""
        return (self._cpu.sample(), self._disk.sample())

    def close(self) -> None:
        """Release underlying OS handles."""
        self._disk.close()
