import platform
import re
import subprocess


def set_volume(level):
    level = max(0, min(100, int(level)))
    os_name = platform.system()

    if os_name == "Windows":
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMasterVolumeLevelScalar(level / 100, None)

    elif os_name == "Linux":
        subprocess.run(
            ["amixer", "-D", "pulse", "sset", "Master", f"{level}%"],
            check=False,
        )


def get_volume():
    os_name = platform.system()
    try:
        if os_name == "Windows":
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            return int(volume.GetMasterVolumeLevelScalar() * 100)

        output = subprocess.check_output(
            ["amixer", "-D", "pulse", "get", "Master"],
            text=True,
        )
        encontrado = re.search(r"\[(\d+)%\]", output)
        if encontrado:
            return int(encontrado.group(1))
    except (OSError, ValueError, subprocess.CalledProcessError, AttributeError) as erro:
        print(f"Volume indisponível: {erro}")
    return 50
