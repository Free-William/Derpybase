	.file	"k.c"
	.text
	.p2align 4
	.globl	derpish
	.type	derpish, @function
derpish:
	endbr64
	testq	%rdx, %rdx
	jle	.L11
	leaq	-1(%rdx), %rax
	pushq	%r12
	movq	%rdi, %r9
	movq	%r8, %r12
	pushq	%rbp
	andq	$-64, %rax
	movq	%rcx, %rbp
	movq	%rdx, %r11
	pushq	%rbx
	movq	%rsi, %rbx
	leaq	-64(%rdx), %rsi
	xorl	%ecx, %ecx
	subq	%rax, %rsi
	movl	$1, %r8d
	.p2align 4,,10
	.p2align 3
.L5:
	movq	$-1, %rax
	shlx	%r11, %r8, %r10
	subq	$1, %r10
	cmpq	$64, %r11
	cmovge	%rax, %r10
	xorl	%eax, %eax
	xorl	%edi, %edi
	.p2align 4,,10
	.p2align 3
.L4:
	movl	(%r9,%rax,4), %edx
	subl	$1, %edx
	cmpl	$1, %edx
	setbe	%dl
	movzbl	%dl, %edx
	shlx	%rax, %rdx, %rdx
	addq	$1, %rax
	orq	%rdx, %rdi
	cmpq	$64, %rax
	jne	.L4
	movq	(%rbx,%rcx,8), %rax
	subq	$64, %r11
	movq	%r10, (%r12,%rcx,8)
	addq	$256, %r9
	andq	%r10, %rax
	andq	%rdi, %rax
	movq	%rax, 0(%rbp,%rcx,8)
	addq	$1, %rcx
	cmpq	%r11, %rsi
	jne	.L5
	popq	%rbx
	popq	%rbp
	popq	%r12
	ret
.L11:
	ret
	.size	derpish, .-derpish
	.ident	"GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0"
	.section	.note.GNU-stack,"",@progbits
	.section	.note.gnu.property,"a"
	.align 8
	.long	1f - 0f
	.long	4f - 1f
	.long	5
0:
	.string	"GNU"
1:
	.align 8
	.long	0xc0000002
	.long	3f - 2f
2:
	.long	0x3
3:
	.align 8
4:
