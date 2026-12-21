import re

_R9_STANDALONE_I = re.compile(r"""(?<![^ ,;:!?'"])i(?![^ ,;:!?'"])""")


def apply_r9(piece: str) -> str:
    """R9: Replace standalone lowercase 'i' with 'I' in a text piece.

    A lowercase 'i' is standalone when each side is the start or end of the
    text piece, a space, or one of: , ; : ! ? ' "
    """
    return _R9_STANDALONE_I.sub("I", piece)
