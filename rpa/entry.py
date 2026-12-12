"""复制到影刀的 dispatch_entry 模块，将默认目录改为本机项目的 src 目录。"""
def main(args):
    import os
    import sys
    from pathlib import Path
    source = Path(os.environ.get("DISPATCH_SRC", str(Path.home() / "dispatch-check" / "src")))
    if not source.is_absolute() or not (source / "robot.py").is_file():
        raise FileNotFoundError("请将 DISPATCH_SRC 设为本项目 src 目录的绝对路径，重启影刀后再试")
    sys.path.insert(0, str(source))
    try:
        import robot
        return robot.main(args)
    finally:
        sys.path.remove(str(source))
