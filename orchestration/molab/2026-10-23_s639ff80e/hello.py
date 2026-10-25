import marimo as mo
import marimo._code_mode as cm

ctx = cm.get_context()
print(f"{len(ctx.cells)} cells")
for c in ctx.cells:
    print(f"--- {c.id} name={c.name} status={c.status}\n{c.code[:300]}")

mo.status.toast(
    "♟️ Claude has entered the board!",
    "Your pair-programming partner is connected and ready. Your move! 🚀",
)
print("toast sent")
