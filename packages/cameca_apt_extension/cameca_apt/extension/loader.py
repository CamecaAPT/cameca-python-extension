import hashlib
import importlib.util
import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def load_file(path):
    logger.debug("Loading extension file: %s", path)
    ext_dir = str(Path(path).parent)
    # Ensure file directory is added to sys.path to support relative imports
    if ext_dir not in sys.path:
        sys.path.insert(0, ext_dir)
    name = f"_extension_{hashlib.md5(path.encode()).hexdigest()}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None:
        raise RuntimeError(f"Could not create ModuleSpec for file: {path}")
    if spec.loader is None:
        raise RuntimeError(f"ModuleSpec for file does not have a valid loader: {path}")
    module = importlib.util.module_from_spec(spec)
    if module is None:
        raise RuntimeError(f"Could not creact ModuleType for file: {path}")
    spec.loader.exec_module(module)
