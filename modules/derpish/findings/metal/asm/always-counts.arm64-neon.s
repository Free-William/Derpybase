	.text
	.file	"always-counts-k.c"
	.section	.rodata.cst16,"aM",@progbits,16
	.p2align	4, 0x0                          // -- Begin function derpish
.LCPI0_0:
	.xword	0                               // 0x0
	.xword	64                              // 0x40
	.text
	.globl	derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x8, x2, #1
	b.lt	.LBB0_9
// %bb.1:
	lsr	x10, x8, #6
	cmp	x2, #193
	mov	x9, xzr
	b.lo	.LBB0_6
// %bb.2:
	sub	x8, x3, x4
	cmp	x8, #32
	mov	x8, x9
	b.lo	.LBB0_7
// %bb.3:
	add	x11, x10, #1
	mov	w9, #128                        // =0x80
	mov	w13, #63                        // =0x3f
	movi	v1.2d, #0xffffffffffffffff
	mov	w14, #256                       // =0x100
	dup	v0.2d, x2
	adrp	x12, .LCPI0_0
	and	x8, x11, #0x7fffffffffffffc
	dup	v2.2d, x9
	dup	v3.2d, x13
	dup	v4.2d, x14
	lsl	x9, x8, #6
	ldr	q5, [x12, :lo12:.LCPI0_0]
	add	x12, x4, #16
	add	x13, x3, #16
	mov	x14, x8
.LBB0_4:                                // =>This Inner Loop Header: Depth=1
	sub	v6.2d, v0.2d, v5.2d
	add	v5.2d, v5.2d, v4.2d
	subs	x14, x14, #4
	sub	v7.2d, v6.2d, v2.2d
	cmgt	v16.2d, v6.2d, v3.2d
	ushl	v6.2d, v1.2d, v6.2d
	orn	v6.16b, v16.16b, v6.16b
	cmgt	v17.2d, v7.2d, v3.2d
	ushl	v7.2d, v1.2d, v7.2d
	orn	v7.16b, v17.16b, v7.16b
	stp	q6, q7, [x12, #-16]
	add	x12, x12, #32
	stp	q6, q7, [x13, #-16]
	add	x13, x13, #32
	b.ne	.LBB0_4
// %bb.5:
	cmp	x11, x8
	b.ne	.LBB0_7
	b	.LBB0_9
.LBB0_6:
	mov	x8, x9
.LBB0_7:
	lsl	x12, x8, #3
	sub	x10, x10, x8
	mov	x13, #-1                        // =0xffffffffffffffff
	add	x10, x10, #1
	add	x11, x4, x12
	add	x12, x3, x12
.LBB0_8:                                // =>This Inner Loop Header: Depth=1
	sub	x9, x2, x9
	add	x8, x8, #1
	lsl	x14, x13, x9
	cmp	x9, #63
	lsl	x9, x8, #6
	csinv	x14, x13, x14, gt
	subs	x10, x10, #1
	str	x14, [x11], #8
	str	x14, [x12], #8
	b.ne	.LBB0_8
.LBB0_9:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
