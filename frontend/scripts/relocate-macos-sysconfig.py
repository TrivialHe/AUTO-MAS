"""Make the copied uv-managed interpreter's build variables follow its .app."""

import runpy
import shlex
import sys
from pathlib import Path


def render(value, prefix):
    if not isinstance(value, str) or prefix not in value:
        return repr(value)
    marker = "@AUTO_MAS_PYTHON_ROOT@"
    template = value.replace(prefix, marker)
    if template == marker or (
        template.startswith(marker + "/")
        and template.count(marker) == 1
        and not any(c.isspace() for c in template)
    ):
        return f"_prefix + {template[len(marker) :]!r}"
    # Compiler flags and make directory lists contain multiple shell arguments.
    # Tokenize before inserting the destination, which may itself contain spaces.
    args = shlex.split(template)
    return f"_join(arg.replace({marker!r}, _prefix) for arg in {args!r})"


def main():
    root = Path(sys.executable).resolve().parent.parent
    module = root / "lib/python3.12/_sysconfigdata__darwin_darwin.py"
    variables = runpy.run_path(str(module))["build_time_vars"]
    prefix = variables["prefix"]
    lines = (
        f"    {key!r}: {render(value, prefix)},\n" for key, value in variables.items()
    )
    module.write_text(
        "# Generated for the relocatable AUTO-MAS Python runtime.\n"
        "from pathlib import Path\nfrom shlex import join as _join\n\n"
        "_prefix = str(Path(__file__).resolve().parents[2])\n"
        "build_time_vars = {\n" + "".join(lines) + "}\n",
        encoding="utf-8",
    )

    import sysconfig

    if Path(sysconfig.get_config_var("BINDIR")) != root / "bin":
        raise RuntimeError("Embedded Python BINDIR does not match its executable")


if __name__ == "__main__":
    main()
