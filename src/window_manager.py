"""Window management for positioning game and chat windows on macOS."""

import logging
import subprocess
import time

logger = logging.getLogger(__name__)


def get_screen_size() -> tuple[int, int]:
    """Return (width, height) of the main display."""
    script = 'tell application "Finder" to get bounds of window of desktop'
    try:
        out = subprocess.check_output(["osascript", "-e", script], text=True).strip()
        parts = [int(x.strip()) for x in out.split(",")]
        return parts[2], parts[3]
    except Exception:
        # Fallback: use system_profiler
        try:
            out = subprocess.check_output(
                ["system_profiler", "SPDisplaysDataType"], text=True
            )
            for line in out.splitlines():
                if "Resolution" in line:
                    # e.g. "Resolution: 3456 x 2234 Retina"
                    parts = line.split(":")[1].strip().split()
                    return int(parts[0]), int(parts[2])
        except Exception:
            pass
    logger.warning("Could not detect screen size, defaulting to 2560x1440")
    return 2560, 1440


def position_window(app_name: str, x: int, y: int, width: int, height: int) -> bool:
    """Position and resize a window using AppleScript.

    Returns True on success.
    """
    script = f'''
    tell application "System Events"
        tell process "{app_name}"
            set frontmost to true
            delay 0.3
            try
                set position of window 1 to {{{x}, {y}}}
                set size of window 1 to {{{width}, {height}}}
            end try
        end tell
    end tell
    '''
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=10,
        )
        logger.info(f"Positioned {app_name} at ({x},{y}) size {width}x{height}")
        return True
    except Exception as e:
        logger.warning(f"Failed to position {app_name}: {e}")
        return False


def open_url_in_browser(url: str) -> None:
    """Open a URL in the default browser."""
    subprocess.Popen(["open", url])


def position_browser_window(x: int, y: int, width: int, height: int) -> bool:
    """Position the frontmost browser window.

    Tries Safari, Chrome, and Arc in order.
    """
    for browser in ["Safari", "Google Chrome", "Arc"]:
        try:
            # Check if browser is running
            result = subprocess.run(
                ["osascript", "-e", f'tell application "System Events" to '
                 f'(name of processes) contains "{browser}"'],
                capture_output=True, text=True, timeout=5,
            )
            if "true" in result.stdout.lower():
                return position_window(browser, x, y, width, height)
        except Exception:
            continue
    logger.warning("No browser found to position")
    return False


def arrange_windows(
    game_app_name: str = "Civilization VI",
    game_ratio: float = 0.70,
    padding: int = 0,
) -> None:
    """Arrange game and browser windows side by side.

    Args:
        game_app_name: Process name of the game.
        game_ratio: Fraction of screen width for the game (0-1).
        padding: Pixels of padding between windows.
    """
    screen_w, screen_h = get_screen_size()
    menu_bar_height = 25  # macOS menu bar

    game_w = int(screen_w * game_ratio) - padding
    chat_w = screen_w - game_w - padding
    win_h = screen_h - menu_bar_height

    # Position game on the left
    position_window(game_app_name, 0, menu_bar_height, game_w, win_h)
    time.sleep(0.5)

    # Position browser on the right
    position_browser_window(game_w + padding, menu_bar_height, chat_w, win_h)


def launch_civ6_via_steam(
    app_id: str = "289070",
    launch_args: list[str] | None = None,
) -> None:
    """Launch Civilization VI through Steam."""
    cmd = ["open", "-a", "Steam", "--args", "-applaunch", app_id]
    if launch_args:
        cmd.extend(launch_args)
    logger.info(f"Launching Civ VI: {' '.join(cmd)}")
    subprocess.Popen(cmd)


def wait_for_window(
    title_search: str = "Civilization VI",
    timeout: int = 120,
    poll_interval: int = 3,
) -> bool:
    """Poll until a window matching *title_search* appears.

    Returns True if found within timeout, False otherwise.
    """
    from src.capture import find_window  # Avoid circular import

    start = time.time()
    while time.time() - start < timeout:
        if find_window(title_search) is not None:
            logger.info(f"Window '{title_search}' found")
            return True
        time.sleep(poll_interval)

    logger.warning(f"Timed out waiting for window '{title_search}'")
    return False
