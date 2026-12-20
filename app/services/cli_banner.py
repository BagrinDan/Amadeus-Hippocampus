"""ASCII-баннер для CLI."""

LOGO = r"""
   ___                 __
  / _ | __ _  ___  ___/ /__ __ __ ___
 / __ |/  ' \/ _ `/ _  / -_) // (__-<
/_/ |_/_/_/_/\_,_/\_,_/\__/\_,_/___/
""".strip("\n").splitlines()


def render_banner(model: str) -> str:
    """Логотип; статус дописывается справа от последней строки."""
    *top, last = LOGO
    status = f"Hippocampus · {model} · /help — команды"
    return "\n".join(["", *top, f"{last}   {status}", ""])
