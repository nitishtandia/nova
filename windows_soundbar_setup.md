# LG SQ75TR(D8) Windows soundbar setup

1. Pair and connect **lg_soundbar** once in **Windows Settings → Bluetooth & devices**.
2. Download the free portable **SoundVolumeView** ZIP from NirSoft: https://www.nirsoft.net/utils/sound_volume_view.html
3. Extract `SoundVolumeView.exe` into the same folder as `windows_satellite.py`.
4. Stop the old satellite with `Ctrl+C`, then run `python windows_satellite.py` again.
5. In Nova, press **USE LG_SOUNDBAR**.

Nova then changes the default Windows output silently. Bluetooth pairing/reconnection itself remains handled by Windows; if the soundbar is off or not connected, turn it on/connect it in Windows Bluetooth settings first.
