"""
patch_langgraph.py
------------------
Applied during Docker build to fix incompatibilities between
langgraph 1.0.10 and langgraph-prebuilt 1.0.10.
"""
import site
import os

sp = site.getsitepackages()[0]

# Patch 1: jsonplus.py — Reviver() no longer accepts allowed_objects
f1 = os.path.join(sp, "langgraph/checkpoint/serde/jsonplus.py")
txt = open(f1).read()
txt = txt.replace('Reviver(allowed_objects="core")', "Reviver()")
open(f1, "w").write(txt)
print("Patch 1 applied: jsonplus.py")

# Patch 2: tool_node.py — ExecutionInfo / ServerInfo missing from runtime
f2 = os.path.join(sp, "langgraph/prebuilt/tool_node.py")
txt = open(f2).read()
txt = txt.replace(
    "from langgraph.runtime import ExecutionInfo, ServerInfo  # noqa: TC002",
    "class ExecutionInfo: pass\nclass ServerInfo: pass",
)
open(f2, "w").write(txt)
print("Patch 2 applied: tool_node.py")

# Patch 3: runtime.py — add missing execution_info and server_info fields
f3 = os.path.join(sp, "langgraph/runtime.py")
txt = open(f3).read()
if "execution_info" not in txt:
    txt = txt.replace(
        "previous: Any = field(default=None)",
        "previous: Any = field(default=None)\n    execution_info: Any = field(default=None)\n    server_info: Any = field(default=None)",
    )
    open(f3, "w").write(txt)
    print("Patch 3 applied: runtime.py")
else:
    print("Patch 3 skipped: runtime.py already patched")

print("All langgraph patches applied successfully.")
