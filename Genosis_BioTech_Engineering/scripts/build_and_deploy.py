"""Package Genosis BioTech Engineering as a standalone exe + desktop shortcut."""

import os
import subprocess
import sys


def build_and_deploy_desktop():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(base_dir)

    print("=" * 80)
    print(" [*] PACKAGING: Genosis BioTech Engineering (GENOSIS-Class Combat Cyborg)")
    print(f" [*] Working Directory: {base_dir}")
    print("=" * 80)

    # 1. Ensure Icon Exists
    icon_path = os.path.join(base_dir, "assets", "genosis_mask.ico")
    if not os.path.exists(icon_path):
        print("[*] Generating App Icon...")
        icon_script = os.path.join(base_dir, "create_icon.py")
        subprocess.run([sys.executable, icon_script], check=True)

    # 2. PyInstaller Build
    dist_dir = os.path.join(base_dir, "dist")
    exe_name = "Genosis_BioTech_Engineering"

    pyinstaller_cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--name", exe_name,
        "--icon", icon_path,
        "--add-data", f"{os.path.join(base_dir, 'assets')}{os.pathsep}assets",
        os.path.join(base_dir, "genosis_biotech.py"),
    ]
    print(f"[*] Running PyInstaller build: {' '.join(pyinstaller_cmd)}")
    subprocess.run(pyinstaller_cmd, check=True)

    output_exe = os.path.join(dist_dir, exe_name, f"{exe_name}.exe")
    if not os.path.exists(output_exe):
        raise FileNotFoundError(f"Built executable not found at: {output_exe}")

    print(f"[OK] Executable built successfully: {output_exe}")

    # 3. Create Windows Desktop Shortcut (.lnk)
    desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
    shortcut_path = os.path.join(desktop_dir, "Genosis BioTech Engineering.lnk")
    print(f"[*] Installing Desktop Shortcut to: {shortcut_path}")
    vbs_script = f"""
    Set oWS = WScript.CreateObject("WScript.Shell")
    sLinkFile = "{shortcut_path}"
    Set oLink = oWS.CreateShortcut(sLinkFile)
    oLink.TargetPath = "{output_exe}"
    oLink.WorkingDirectory = "{os.path.dirname(output_exe)}"
    oLink.Description = "Genosis BioTech Engineering - Combat Cyborg Blueprint & Diagnostics"
    oLink.IconLocation = "{icon_path},0"
    oLink.Save
    """

    temp_vbs = os.path.join(base_dir, "temp_shortcut.vbs")
    with open(temp_vbs, "w", encoding="utf-8") as f:
        f.write(vbs_script)

    subprocess.run(["cscript", "//nologo", temp_vbs], check=True)
    if os.path.exists(temp_vbs):
        os.remove(temp_vbs)

    print("=" * 80)
    print(" [OK] DEPLOYMENT COMPLETE")
    print(f" Executable: {output_exe}")
    print(f" Shortcut:   {shortcut_path}")
    print("=" * 80)


if __name__ == "__main__":
    build_and_deploy_desktop()
