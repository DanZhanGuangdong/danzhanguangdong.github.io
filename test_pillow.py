try:
    from PIL import Image, ImageDraw, ImageFont
    print("Pillow is installed and working!")
except ImportError:
    print("Pillow is NOT installed.")
except Exception as e:
    print(f"An error occurred: {e}")
