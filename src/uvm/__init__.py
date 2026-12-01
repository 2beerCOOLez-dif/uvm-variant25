"""Ассемблер и учебная виртуальная машина варианта 25."""

from .assembler import assemble, assemble_file
from .models import Instruction

__all__ = ["Instruction", "assemble", "assemble_file"]
