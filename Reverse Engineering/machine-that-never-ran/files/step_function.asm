
the-machine:     file format elf64-x86-64


Disassembly of section .text:

0000000001003780 <.text+0x9f0>:
 1003780:	cmp    edi,0x5
 1003783:	setae  al
 1003786:	cmp    esi,0x6
 1003789:	setae  r10b
 100378d:	or     r10b,al
 1003790:	jne    0x1003bd6
 1003796:	push   rbp
 1003797:	mov    rbp,rsp
 100379a:	push   r15
 100379c:	push   r14
 100379e:	push   r13
 10037a0:	push   r12
 10037a2:	push   rbx
 10037a3:	sub    rsp,0x58
 10037a7:	mov    r10d,edi
 10037aa:	mov    r11,QWORD PTR [r10*8+0x10003b0]
 10037b2:	mov    eax,esi
 10037b4:	movzx  ebx,BYTE PTR [r11+rax*1]
 10037b9:	cmp    ebx,0x2e
 10037bc:	je     0x1003bc8
 10037c2:	add    ebx,0xffffffbe
 10037c5:	cmp    ebx,0x16
 10037c8:	ja     0x1003bc8
 10037ce:	mov    r15b,0x1
 10037d1:	lea    r11,[rbp-0x48]
 10037d5:	jmp    QWORD PTR [rbx*8+0x1000270]
 10037dc:	mov    r14d,0x1
 10037e2:	xor    ebx,ebx
 10037e4:	jmp    0x100382f
 10037e6:	mov    r14d,0x2
 10037ec:	xor    ebx,ebx
 10037ee:	jmp    0x100382f
 10037f0:	mov    DWORD PTR [rbp-0x48],0x0
 10037f7:	mov    r11b,0x1
 10037fa:	mov    QWORD PTR [rbp-0x38],r11
 10037fe:	mov    r14d,0x1
 1003804:	lea    r11,[rbp-0x58]
 1003808:	mov    ebx,0x3
 100380d:	xor    r15d,r15d
 1003810:	jmp    0x1003837
 1003812:	mov    DWORD PTR [rbp-0x48],0x1
 1003819:	mov    DWORD PTR [rbp-0x58],0x2
 1003820:	mov    r14d,0x3
 1003826:	lea    r11,[rbp-0x64]
 100382a:	xor    ebx,ebx
 100382c:	xor    r15d,r15d
 100382f:	mov    QWORD PTR [rbp-0x38],0x0
 1003837:	mov    DWORD PTR [r11],r14d
 100383a:	lea    r10,[r10+r10*2]
 100383e:	lea    r11,[rax*4+0x0]
 1003846:	mov    QWORD PTR [rbp-0x50],r10
 100384a:	mov    QWORD PTR [rbp-0x78],r11
 100384e:	mov    r13d,DWORD PTR [r11+r10*8+0x10085b0]
 1003856:	mov    r12d,r13d
 1003859:	add    r12d,ebx
 100385c:	lea    r10d,[r13+rbx*1+0x3]
 1003861:	cmovns r10d,r12d
 1003865:	and    r10d,0xfffffffc
 1003869:	sub    r12d,r10d
 100386c:	mov    r10d,DWORD PTR [rbp-0x48]
 1003870:	mov    ebx,r13d
 1003873:	add    ebx,r10d
 1003876:	lea    r14d,[r13+r10*1+0x3]
 100387b:	cmovns r14d,ebx
 100387f:	and    r14d,0xfffffffc
 1003883:	test   r15b,r15b
 1003886:	jne    0x10038ce
 1003888:	mov    r10d,DWORD PTR [rbp-0x58]
 100388c:	mov    r11d,r13d
 100388f:	add    r11d,r10d
 1003892:	lea    r10d,[r13+r10*1+0x3]
 1003897:	cmovns r10d,r11d
 100389b:	and    r10d,0xfffffffc
 100389f:	sub    r11d,r10d
 10038a2:	mov    DWORD PTR [rbp-0x30],r11d
 10038a6:	cmp    BYTE PTR [rbp-0x38],0x0
 10038aa:	je     0x10038ae
 10038ac:	jmp    0x10038ce
 10038ae:	mov    r10d,DWORD PTR [rbp-0x64]
 10038b2:	mov    r11d,r15d
 10038b5:	mov    r15d,r13d
 10038b8:	add    r13d,r10d
 10038bb:	lea    r10d,[r15+r10*1+0x3]
 10038c0:	mov    r15d,r11d
 10038c3:	cmovns r10d,r13d
 10038c7:	and    r10d,0xfffffffc
 10038cb:	sub    r13d,r10d
 10038ce:	sub    ebx,r14d
 10038d1:	cmp    r12d,edx
 10038d4:	je     0x10038fb
 10038d6:	cmp    ebx,edx
 10038d8:	je     0x10038fb
 10038da:	test   r15b,r15b
 10038dd:	jne    0x1003bc8
 10038e3:	cmp    DWORD PTR [rbp-0x30],edx
 10038e6:	je     0x10038fb
 10038e8:	cmp    BYTE PTR [rbp-0x38],0x0
 10038ec:	jne    0x1003bc8
 10038f2:	cmp    r13d,edx
 10038f5:	jne    0x1003bc8
 10038fb:	mov    r10,QWORD PTR [rbp-0x50]
 10038ff:	lea    r11,[rax*4+0x0]
 1003907:	mov    r14d,DWORD PTR [r11+r10*8+0x1008630]
 100390f:	cmp    r14d,0x1
 1003913:	jg     0x1003bc8
 1003919:	mov    DWORD PTR [rbp-0x44],r15d
 100391d:	lea    r10d,[rdi-0x1]
 1003921:	xor    r15d,r15d
 1003924:	cmp    r10d,0x4
 1003928:	ja     0x1003968
 100392a:	mov    r11d,r10d
 100392d:	lea    r11,[r11+r11*2]
 1003931:	lea    r15,[rax*4+0x0]
 1003939:	cmp    DWORD PTR [r15+r11*8+0x1008630],0x0
 1003942:	mov    r15d,0x0
 1003948:	jle    0x1003968
 100394a:	test   r9d,r9d
 100394d:	sete   r11b
 1003951:	xor    r10d,ecx
 1003954:	mov    r15d,esi
 1003957:	xor    r15d,r8d
 100395a:	or     r15d,r10d
 100395d:	setne  r10b
 1003961:	or     r10b,r11b
 1003964:	movzx  r15d,r10b
 1003968:	mov    r10,QWORD PTR [rbp-0x50]
 100396c:	lea    r11,[r10*8+0x1008630]
 1003974:	cmp    esi,0x4
 1003977:	mov    QWORD PTR [rbp-0x40],r11
 100397b:	mov    DWORD PTR [rbp-0x2c],r14d
 100397f:	ja     0x10039bc
 1003981:	lea    r10d,[rsi+0x1]
 1003985:	mov    r11d,r10d
 1003988:	mov    r14,QWORD PTR [rbp-0x40]
 100398c:	cmp    DWORD PTR [r14+r11*4],0x0
 1003991:	mov    r11,QWORD PTR [rbp-0x40]
 1003995:	jle    0x10039b8
 1003997:	mov    r11d,edi
 100399a:	xor    r11d,ecx
 100399d:	xor    r10d,r8d
 10039a0:	test   r9d,r9d
 10039a3:	mov    r14d,0x1
 10039a9:	cmove  r15d,r14d
 10039ad:	or     r10d,r11d
 10039b0:	mov    r11,QWORD PTR [rbp-0x40]
 10039b4:	cmovne r15d,r14d
 10039b8:	mov    r14d,DWORD PTR [rbp-0x2c]
 10039bc:	cmp    edi,0x3
 10039bf:	ja     0x1003a13
 10039c1:	mov    DWORD PTR [rbp-0x5c],r15d
 10039c5:	lea    r10d,[rdi+0x1]
 10039c9:	mov    r11d,r10d
 10039cc:	lea    r11,[r11+r11*2]
 10039d0:	lea    r15,[rax*4+0x0]
 10039d8:	cmp    DWORD PTR [r15+r11*8+0x1008630],0x0
 10039e1:	jle    0x1003a0b
 10039e3:	xor    r10d,ecx
 10039e6:	mov    DWORD PTR [rbp-0x60],r10d
 10039ea:	mov    r11d,esi
 10039ed:	xor    r11d,r8d
 10039f0:	test   r9d,r9d
 10039f3:	mov    r15d,DWORD PTR [rbp-0x5c]
 10039f7:	mov    r10d,0x1
 10039fd:	cmove  r15d,r10d
 1003a01:	or     r11d,DWORD PTR [rbp-0x60]
 1003a05:	cmovne r15d,r10d
 1003a09:	jmp    0x1003a0f
 1003a0b:	mov    r15d,DWORD PTR [rbp-0x5c]
 1003a0f:	mov    r11,QWORD PTR [rbp-0x40]
 1003a13:	lea    r10d,[rsi-0x1]
 1003a17:	cmp    r10d,0x5
 1003a1b:	ja     0x1003a4c
 1003a1d:	mov    r11d,r10d
 1003a20:	mov    r14,QWORD PTR [rbp-0x40]
 1003a24:	cmp    DWORD PTR [r14+r11*4],0x0
 1003a29:	mov    r11,QWORD PTR [rbp-0x40]
 1003a2d:	jle    0x1003a48
 1003a2f:	xor    ecx,edi
 1003a31:	xor    r10d,r8d
 1003a34:	test   r9d,r9d
 1003a37:	mov    r8d,0x1
 1003a3d:	cmove  r15d,r8d
 1003a41:	or     r10d,ecx
 1003a44:	cmovne r15d,r8d
 1003a48:	mov    r14d,DWORD PTR [rbp-0x2c]
 1003a4c:	cmp    r14d,0x1
 1003a50:	sete   cl
 1003a53:	test   r15d,r15d
 1003a56:	setne  r8b
 1003a5a:	or     r8b,cl
 1003a5d:	add    r14d,0x1
 1003a61:	mov    DWORD PTR [r11+rax*4],r14d
 1003a65:	mov    r9,QWORD PTR [rbp-0x50]
 1003a69:	mov    r10,QWORD PTR [rbp-0x78]
 1003a6d:	mov    eax,DWORD PTR [r10+r9*8+0x10085b0]
 1003a75:	movzx  ecx,r8b
 1003a79:	lea    eax,[rax+rcx*2]
 1003a7c:	add    eax,0x1
 1003a7f:	and    eax,0x3
 1003a82:	mov    DWORD PTR [r10+r9*8+0x10085b0],eax
 1003a8a:	lea    r9d,[rdx+0x1]
 1003a8e:	and    r9d,0x3
 1003a92:	cmp    r12d,r9d
 1003a95:	mov    QWORD PTR [rbp-0x70],rdx
 1003a99:	mov    QWORD PTR [rbp-0x50],r9
 1003a9d:	je     0x1003abb
 1003a9f:	cmp    ebx,r9d
 1003aa2:	je     0x1003abb
 1003aa4:	cmp    BYTE PTR [rbp-0x44],0x0
 1003aa8:	jne    0x1003b07
 1003aaa:	cmp    DWORD PTR [rbp-0x30],r9d
 1003aae:	je     0x1003abb
 1003ab0:	cmp    BYTE PTR [rbp-0x38],0x0
 1003ab4:	jne    0x1003b07
 1003ab6:	cmp    r13d,r9d
 1003ab9:	jne    0x1003b07
 1003abb:	lea    ecx,[r9*4+0x0]
 1003ac3:	mov    eax,DWORD PTR [rcx+0x1000200]
 1003ac9:	add    eax,edi
 1003acb:	mov    ecx,DWORD PTR [rcx+0x1000240]
 1003ad1:	add    ecx,esi
 1003ad3:	lea    r8d,[rdx-0x1]
 1003ad7:	and    r8d,0x3
 1003adb:	mov    r14,rdi
 1003ade:	mov    edi,eax
 1003ae0:	mov    r15,rsi
 1003ae3:	mov    esi,ecx
 1003ae5:	mov    edx,r8d
 1003ae8:	mov    ecx,r14d
 1003aeb:	mov    r8d,r15d
 1003aee:	mov    r9d,0x1
 1003af4:	call   0x1003780
 1003af9:	mov    r9,QWORD PTR [rbp-0x50]
 1003afd:	mov    rdx,QWORD PTR [rbp-0x70]
 1003b01:	mov    rdi,r14
 1003b04:	mov    rsi,r15
 1003b07:	mov    eax,edx
 1003b09:	and    eax,0x3
 1003b0c:	mov    r8d,eax
 1003b0f:	xor    r8d,0x2
 1003b13:	cmp    r12d,r8d
 1003b16:	je     0x1003b34
 1003b18:	cmp    ebx,r8d
 1003b1b:	je     0x1003b34
 1003b1d:	cmp    BYTE PTR [rbp-0x44],0x0
 1003b21:	jne    0x1003b77
 1003b23:	cmp    DWORD PTR [rbp-0x30],r8d
 1003b27:	je     0x1003b34
 1003b29:	cmp    BYTE PTR [rbp-0x38],0x0
 1003b2d:	jne    0x1003b77
 1003b2f:	cmp    r13d,r8d
 1003b32:	jne    0x1003b77
 1003b34:	shl    r8d,0x2
 1003b38:	mov    ecx,DWORD PTR [r8+0x1000200]
 1003b3f:	add    ecx,edi
 1003b41:	mov    r8d,DWORD PTR [r8+0x1000240]
 1003b48:	add    r8d,esi
 1003b4b:	mov    r14,rdi
 1003b4e:	mov    edi,ecx
 1003b50:	mov    r15,rsi
 1003b53:	mov    esi,r8d
 1003b56:	mov    edx,eax
 1003b58:	mov    ecx,r14d
 1003b5b:	mov    r8d,r15d
 1003b5e:	mov    r9d,0x1
 1003b64:	call   0x1003780
 1003b69:	mov    r9,QWORD PTR [rbp-0x50]
 1003b6d:	mov    rdx,QWORD PTR [rbp-0x70]
 1003b71:	mov    rdi,r14
 1003b74:	mov    rsi,r15
 1003b77:	add    edx,0xffffffff
 1003b7a:	and    edx,0x3
 1003b7d:	cmp    r12d,edx
 1003b80:	mov    eax,DWORD PTR [rbp-0x44]
 1003b83:	je     0x1003b9d
 1003b85:	cmp    ebx,edx
 1003b87:	je     0x1003b9d
 1003b89:	test   al,al
 1003b8b:	jne    0x1003bc8
 1003b8d:	cmp    DWORD PTR [rbp-0x30],edx
 1003b90:	je     0x1003b9d
 1003b92:	cmp    BYTE PTR [rbp-0x38],0x0
 1003b96:	jne    0x1003bc8
 1003b98:	cmp    r13d,edx
 1003b9b:	jne    0x1003bc8
 1003b9d:	shl    edx,0x2
 1003ba0:	mov    eax,DWORD PTR [rdx+0x1000200]
 1003ba6:	add    eax,edi
 1003ba8:	mov    edx,DWORD PTR [rdx+0x1000240]
 1003bae:	add    edx,esi
 1003bb0:	mov    rcx,rdi
 1003bb3:	mov    edi,eax
 1003bb5:	mov    r8,rsi
 1003bb8:	mov    esi,edx
 1003bba:	mov    edx,r9d
 1003bbd:	mov    r9d,0x1
 1003bc3:	call   0x1003780
 1003bc8:	add    rsp,0x58
 1003bcc:	pop    rbx
 1003bcd:	pop    r12
 1003bcf:	pop    r13
 1003bd1:	pop    r14
 1003bd3:	pop    r15
 1003bd5:	pop    rbp
 1003bd6:	ret
