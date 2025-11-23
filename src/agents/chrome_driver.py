"""
Chrome driver wrapper to handle distutils issue
"""
try:
    import undetected_chromedriver as uc
except ModuleNotFoundError as e:
    if 'distutils' in str(e):
        # Install setuptools which includes distutils
        import subprocess
        import sys
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'setuptools'])
        import undetected_chromedriver as uc
    else:
        raise

def create_driver(options):
    """Create undetected Chrome driver"""
    return uc.Chrome(options=options)