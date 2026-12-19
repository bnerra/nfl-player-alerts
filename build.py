import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent
BUILD_DIR = BASE_DIR / "build"
PACKAGE_DIR = BUILD_DIR / "package"
APP_FILES = [
    "app.py",
    "injuries.py",
    "matcher.py",
    "models.py",
    "notifier.py",
    "poller.py",
    "store.py",
    "players.json",
]


def main() -> None:
    shutil.rmtree(BUILD_DIR, ignore_errors=True)
    PACKAGE_DIR.mkdir(parents=True)

    subprocess.run(
        [
            sys.executable, "-m", "pip", "install",
            "-r", str(BASE_DIR / "requirements.txt"),
            "--target", str(PACKAGE_DIR),
            "--platform", "manylinux2014_x86_64",
            "--python-version", "3.13",
            "--only-binary=:all:",
        ],
        check=True,
    )

    for name in APP_FILES:
        shutil.copy(BASE_DIR / name, PACKAGE_DIR)

    zip_path = shutil.make_archive(str(BUILD_DIR / "app"), "zip", PACKAGE_DIR)
    size_mb = Path(zip_path).stat().st_size / 1_000_000
    print(f"Built {zip_path} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()