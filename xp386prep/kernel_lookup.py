"""Source-generated read-only candidate lookup. It is not a Windows #UD handler."""
from .assembler import Assembler,Mem
from .generators import program


def generate():
    a=Assembler();a.emit('pushfd')
    for reg in ('ebx','ecx','edx','esi','edi','ebp'):a.emit('push',reg)
    # EAX=RVA, ESI=image SHA256 pointer, EDX=instruction SHA256 pointer,
    # EDI=index pointer, ECX=readable index length. All memory has to be leased.
    a.emit('mov','ebp','eax');a.emit('cmp','ecx',44);a.branch('jb','miss')
    a.emit('mov','ebx','edi');a.emit('add','ebx','ecx');a.branch('jb','miss')
    for reg in ('esi','edx'):
        a.emit('cmp',reg,0xffffffe0);a.branch('jae','miss')
    for offset,magic in ((0,b'XP38'),(4,b'6I01')):
        a.emit('cmp',Mem('edi',offset),int.from_bytes(magic,'little'));a.branch('jne','miss')
    for offset in range(0,32,4):
        a.emit('mov','ebx',Mem('esi',offset));a.emit('cmp','ebx',Mem('edi',8+offset));a.branch('jne','miss')
    a.emit('mov','esi','ecx');a.emit('sub','esi',44)
    a.emit('mov','ecx',Mem('edi',40));a.emit('cmp','ecx',4097);a.branch('jae','miss')
    a.emit('add','edi',44)
    a.label('next');a.emit('cmp','ecx',0);a.branch('je','miss')
    a.emit('cmp','esi',40);a.branch('jb','miss')
    a.emit('cmp','ebp',Mem('edi'));a.branch('jb','miss');a.branch('jne','advance')
    for offset in range(0,32,4):
        a.emit('mov','ebx',Mem('edx',offset));a.emit('cmp','ebx',Mem('edi',8+offset));a.branch('jne','miss')
    a.emit('mov','eax','edi');a.branch('jmp','done')
    a.label('advance');a.emit('add','edi',40);a.emit('sub','esi',40);a.emit('sub','ecx',1);a.branch('jmp','next')
    a.label('miss');a.emit('xor','eax','eax')
    a.label('done')
    for reg in ('ebp','edi','esi','edx','ecx','ebx'):a.emit('pop',reg)
    a.emit('popfd');a.emit('ret')
    return program('source_dispatch_lookup',a,
                   abi='EAX=RVA; ESI=image hash pointer; EDX=instruction hash pointer; EDI=index; ECX=readable index bytes; EAX returns row pointer or zero',
                   preserves='Other GPRs and entry EFLAGS under the ordinary-call contract',
                   obligations=['Leased readable nonfaulting table and 32-byte hashes; resident valid stack',
                                'Hashes/identity epoch must be derived and validated outside this routine',
                                'Matching returns a syntactic candidate, never an execution admission',
                                'No Windows trap ABI, CPU selector, operand access or kernel hook is bound'])
