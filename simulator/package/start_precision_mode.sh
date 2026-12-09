#!/bin/sh
# macOS / Linux: precision mode (Python 3.10+, numpy, scipy)
cd "$(dirname "$0")/Application"
python3 -c "import numpy, scipy" 2>/dev/null || python3 -m pip install --user -r requirements.txt
python3 server.py --port 8765
