#!/usr/bin/env python3
"""Build the reviewed community GNU QNX compiler in isolated managed storage."""
import json
from syncscan.qnx_toolchain import Toolchain
if __name__=='__main__':print(json.dumps(Toolchain().build(),indent=2))
