	.text
	.file	"larger-count-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x4, #1
	b.lt	.LBB0_6
// %bb.1:
	sub	sp, sp, #272
	ptrue	p0.s
	mov	x11, xzr
	mov	x8, xzr
	mov	x9, #-1                         // =0xffffffffffffffff
	mov	x10, sp
	str	x29, [sp, #256]                 // 8-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x13, x4, x11
	lsl	x14, x8, #3
	mov	x12, xzr
	lsl	x15, x9, x13
	cmp	x13, #63
	ldr	x16, [x1, x14]
	ldr	x13, [x3, x14]
	csinv	x15, x9, x15, gt
	and	x14, x16, x15
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z0.s }, p0/z, [x0, x12, lsl #2]
	ld1w	{ z1.s }, p0/z, [x2, x12, lsl #2]
	smax	z0.s, p0/m, z0.s, z1.s
	st1w	{ z0.s }, p0, [x10, x12, lsl #2]
	incw	x12
	cmp	x12, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q0, q1, [sp]
	add	x12, x7, x11, lsl #2
	and	x11, x14, x13
	str	x11, [x6, x8, lsl #3]
	add	x8, x8, #1
	lsl	x11, x8, #6
	add	x0, x0, #256
	add	x2, x2, #256
	stp	q0, q1, [x12]
	ldp	q2, q0, [sp, #32]
	cmp	x11, x4
	stp	q2, q0, [x12, #32]
	ldp	q1, q0, [sp, #64]
	stp	q1, q0, [x12, #64]
	ldp	q2, q0, [sp, #96]
	stp	q2, q0, [x12, #96]
	ldp	q1, q0, [sp, #128]
	stp	q1, q0, [x12, #128]
	ldp	q2, q0, [sp, #160]
	stp	q2, q0, [x12, #160]
	ldp	q1, q0, [sp, #192]
	stp	q1, q0, [x12, #192]
	ldp	q2, q0, [sp, #224]
	stp	q2, q0, [x12, #224]
	b.lt	.LBB0_2
// %bb.5:
	ldr	x29, [sp, #256]                 // 8-byte Folded Reload
	add	sp, sp, #272
.LBB0_6:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
