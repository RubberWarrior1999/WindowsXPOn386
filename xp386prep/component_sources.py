"""Small source-defined 386 byte-permutation routines, not Windows code dumps."""
import struct
from .assembler import Assembler,Mem


def esi_bswap():
    a=Assembler();a.emit('pushfd');a.emit('xchg32','eax','esi')
    a.emit('xchg8','al','ah');a.emit('rol','eax',16);a.emit('xchg8','al','ah')
    a.emit('xchg32','eax','esi');a.emit('popfd')
    return a.finish()


def block16():
    """Historical data-layout candidate only; its register outputs need context."""
    a=Assembler();a.emit('pushfd');a.emit('cld');a.emit('mov','esi','edx')
    a.emit('lea','edi',Mem('esp',4));a.emit('push8',16);a.emit('pop','ecx')
    start=len(a.data);a.emit('lodsd');a.emit('xchg8','al','ah');a.emit('rol','eax',16)
    a.emit('xchg8','al','ah');a.emit('stosd')
    # LOOP rel8 is an architectural encoding, computed from this source's label.
    at=len(a.data);a.data.extend(b'\xe2'+struct.pack('b',start-at-2))
    a.emit('popfd');a.emit('nop')
    return a.finish()


def relative_jump(origin,destination):
    if any(type(n)is not int or not 0<=n<2**32 for n in (origin,destination)):
        raise ValueError('Expected 32-bit RVAs')
    delta=destination-origin-5
    if not -(1<<31)<=delta<1<<31:raise ValueError('Relative branch out of range')
    return b'\xe9'+struct.pack('<i',delta)
