	.file	"k.c"
	.text
	.p2align 4
	.globl	derpish
	.type	derpish, @function
derpish:
	endbr64
	testq	%rdx, %rdx
	jle	.L10
	leaq	-1(%rdx), %rax
	leaq	-64(%rdx), %r10
	pushq	%r12
	movq	%rsi, %r11
	andq	$-64, %rax
	pushq	%rbp
	movq	%rdi, %rsi
	movq	%r8, %rbp
	pushq	%rbx
	movq	%rdx, %r8
	movq	%rcx, %rbx
	subq	%rax, %r10
	xorl	%r9d, %r9d
	movl	$1, %r12d
	.p2align 4,,10
	.p2align 3
.L5:
	movl	%r8d, %ecx
	movq	%r12, %rdi
	movq	$-1, %rax
	salq	%cl, %rdi
	subq	$1, %rdi
	cmpq	$64, %r8
	cmovge	%rax, %rdi
	xorl	%ecx, %ecx
	xorl	%edx, %edx
	.p2align 4,,10
	.p2align 3
.L4:
	movl	(%rsi,%rcx,4), %eax
	subl	$1, %eax
	cmpl	$1, %eax
	setbe	%al
	movzbl	%al, %eax
	salq	%cl, %rax
	addq	$1, %rcx
	orq	%rax, %rdx
	cmpq	$64, %rcx
	jne	.L4
	movq	(%r11,%r9,8), %rax
	subq	$64, %r8
	movq	%rdi, 0(%rbp,%r9,8)
	addq	$256, %rsi
	andq	%rdi, %rax
	andq	%rdx, %rax
	movq	%rax, (%rbx,%r9,8)
	addq	$1, %r9
	cmpq	%r8, %r10
	jne	.L5
	popq	%rbx
	popq	%rbp
	popq	%r12
	ret
.L10:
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
