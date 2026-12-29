"""Medición de memoria del proceso en Windows. Extracto del validador original."""
import ctypes

def pico_mib():
    class Contadores(ctypes.Structure):
        _fields_ = [("longitud", ctypes.c_uint32), ("faltas", ctypes.c_uint32),
                    ("pico", ctypes.c_size_t), ("actual", ctypes.c_size_t),
                    ("otros", ctypes.c_size_t * 6)]

    m = Contadores()
    m.longitud = ctypes.sizeof(m)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(m), m.longitud):
        raise ctypes.WinError()
    return round(m.pico / 2**20, 2)
