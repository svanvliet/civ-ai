"""Screen capture module for capturing the Civilization VI game window."""

import logging
from typing import Dict, List, Optional, Any
import Quartz
from PIL import Image
import io
from .config import CaptureConfig

logger = logging.getLogger(__name__)


class WindowNotFoundError(Exception):
    """Exception raised when the target window is not found."""
    pass


def list_windows() -> List[Dict[str, Any]]:
    """
    Returns a list of all visible on-screen windows with their titles and window IDs.
    
    Returns:
        List of dictionaries with keys: 'title', 'window_id', 'owner_name', 'bounds'
    """
    # Get list of all windows
    window_list = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
        Quartz.kCGNullWindowID
    )
    
    windows = []
    for window_info in window_list:
        # Extract window information
        title = window_info.get(Quartz.kCGWindowName, "")
        window_id = window_info.get(Quartz.kCGWindowNumber, 0)
        owner_name = window_info.get(Quartz.kCGWindowOwnerName, "")
        bounds = window_info.get(Quartz.kCGWindowBounds, {})
        
        # Filter out windows with empty titles or from system processes
        if (title and 
            title.strip() and 
            owner_name not in ["Window Server", "Dock"] and
            bounds.get("Width", 0) > 0 and 
            bounds.get("Height", 0) > 0):
            
            windows.append({
                "title": title,
                "window_id": window_id,
                "owner_name": owner_name,
                "bounds": bounds
            })
    
    logger.debug(f"Found {len(windows)} visible windows")
    return windows


def find_window(title_search: str, fallback_titles: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
    """
    Finds a window by searching titles (case-insensitive partial match).
    
    Args:
        title_search: Primary title to search for
        fallback_titles: List of fallback titles to try if primary search fails
        
    Returns:
        Window info dict or None if not found
    """
    windows = list_windows()
    
    # Search titles to try (primary + fallbacks)
    search_titles = [title_search]
    if fallback_titles:
        search_titles.extend(fallback_titles)
    
    # Try each search title — match against window title OR owner name
    for search_title in search_titles:
        search_lower = search_title.lower()
        logger.debug(f"Searching for window with title containing: '{search_title}'")
        
        for window in windows:
            if (search_lower in window["title"].lower() or
                    search_lower in window["owner_name"].lower()):
                logger.info(
                    f"Found window: '{window['title']}' "
                    f"(owner: {window['owner_name']}, ID: {window['window_id']})"
                )
                return window
    
    # Log available windows for debugging — include owner name
    available = [f"'{w['title']}' ({w['owner_name']})" for w in windows[:20]]
    if not windows:
        logger.warning(
            "Window not found. No windows visible — Screen Recording "
            "permission may not be granted."
        )
    else:
        logger.warning(f"Window not found. Available windows: {available}")
    
    return None


def capture_window(
    title_search: str = "Civilization VI",
    fallback_titles: Optional[List[str]] = None,
    max_width: int = 1920,
    max_height: int = 1080
) -> Image.Image:
    """
    Captures the window as a PIL Image.
    
    Args:
        title_search: Primary title to search for
        fallback_titles: List of fallback titles to try
        max_width: Maximum width for the captured image
        max_height: Maximum height for the captured image
        
    Returns:
        PIL Image of the captured window
        
    Raises:
        WindowNotFoundError: If the target window is not found
    """
    # Find the window
    window_info = find_window(title_search, fallback_titles)
    if not window_info:
        raise WindowNotFoundError(f"Window with title containing '{title_search}' not found")
    
    window_id = window_info["window_id"]
    
    try:
        # Capture the window using CGWindowListCreateImage
        cg_image = Quartz.CGWindowListCreateImage(
            Quartz.CGRectNull,  # Capture entire window
            Quartz.kCGWindowListOptionIncludingWindow,
            window_id,
            Quartz.kCGWindowImageDefault
        )
        
        if not cg_image:
            raise RuntimeError(f"Failed to capture window {window_id}")
        
        # Convert CGImage to PIL Image
        pil_image = _cgimage_to_pil(cg_image)
        
        # Downscale if necessary while preserving aspect ratio
        if pil_image.width > max_width or pil_image.height > max_height:
            pil_image = _resize_image(pil_image, max_width, max_height)
            logger.info(f"Resized image to {pil_image.width}x{pil_image.height}")
        
        logger.info(f"Successfully captured window '{window_info['title']}' ({pil_image.width}x{pil_image.height})")
        return pil_image
        
    except Exception as e:
        logger.error(f"Failed to capture window {window_id}: {e}")
        raise


def _cgimage_to_pil(cg_image) -> Image.Image:
    """
    Convert a CGImage to PIL Image by extracting pixel data.
    
    Args:
        cg_image: CoreGraphics image object
        
    Returns:
        PIL Image
    """
    # Get image dimensions
    width = Quartz.CGImageGetWidth(cg_image)
    height = Quartz.CGImageGetHeight(cg_image)
    
    # Get data provider and extract pixel data
    data_provider = Quartz.CGImageGetDataProvider(cg_image)
    pixel_data = Quartz.CGDataProviderCopyData(data_provider)
    
    # Convert to PIL Image
    # CGImage uses BGRA format by default on macOS
    pil_image = Image.frombytes("RGBA", (width, height), pixel_data, "raw", "BGRA", 0, 1)
    
    # Convert to RGB (remove alpha channel)
    if pil_image.mode == "RGBA":
        # Create white background
        background = Image.new("RGB", pil_image.size, (255, 255, 255))
        background.paste(pil_image, mask=pil_image.split()[3])  # Use alpha channel as mask
        pil_image = background
    
    return pil_image


def _resize_image(image: Image.Image, max_width: int, max_height: int) -> Image.Image:
    """
    Resize image to fit within max dimensions while preserving aspect ratio.
    
    Args:
        image: PIL Image to resize
        max_width: Maximum width
        max_height: Maximum height
        
    Returns:
        Resized PIL Image
    """
    # Calculate scaling factor to fit within bounds
    width_ratio = max_width / image.width
    height_ratio = max_height / image.height
    scale_factor = min(width_ratio, height_ratio)
    
    # Only resize if image is larger than max dimensions
    if scale_factor < 1.0:
        new_width = int(image.width * scale_factor)
        new_height = int(image.height * scale_factor)
        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    return image


if __name__ == "__main__":
    # Demo script
    print("=== Window Capture Demo ===")
    
    # List all windows
    print("\n1. Listing all visible windows:")
    windows = list_windows()
    for i, window in enumerate(windows[:10]):  # Show first 10
        print(f"  {i+1}. '{window['title']}' ({window['owner_name']}) - ID: {window['window_id']}")
    
    if len(windows) > 10:
        print(f"  ... and {len(windows) - 10} more windows")
    
    # Try to find common windows for testing
    test_titles = ["Terminal", "Finder", "Safari", "Chrome", "Code", "Visual Studio Code"]
    
    print("\n2. Testing window finding:")
    for title in test_titles:
        window = find_window(title)
        if window:
            print(f"  ✓ Found '{title}': {window['title']}")
            
            # Try to capture it
            try:
                print(f"  → Attempting to capture '{window['title']}'...")
                img = capture_window(title, max_width=800, max_height=600)
                print(f"  ✓ Successfully captured {img.width}x{img.height} image")
                break
            except Exception as e:
                print(f"  ✗ Failed to capture: {e}")
        else:
            print(f"  ✗ '{title}' not found")
    
    print("\n3. Testing Civilization VI window search:")
    civ_window = find_window("Civilization VI", ["Civ6", "CIVILIZATION VI"])
    if civ_window:
        print(f"  ✓ Found Civ VI window: '{civ_window['title']}'")
    else:
        print("  ✗ Civilization VI window not found")
    
    print("\nDemo complete!")
