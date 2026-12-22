"""从所选程序目录启动，无需写入该目录。"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
from server.host import main
from server.rules import Problem

if __name__ == "__main__":
    try:
        main(Path(__file__).resolve().parent)
    except Problem as ex:
        print(ex.code + " · " + ex.message, file=sys.stderr)
        sys.exit(2)
    except OSError as ex:
        print("本机文件、服务或端口不可用。请运行诊断。错误编号 " + str(ex.errno), file=sys.stderr)
        sys.exit(3)
