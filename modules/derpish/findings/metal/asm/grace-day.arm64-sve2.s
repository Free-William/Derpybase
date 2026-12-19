	.text
	.file	"grace-day-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x4, #1
	b.lt	.LBB0_10
// %bb.1:
	str	x29, [sp, #-16]!                // 8-byte Folded Spill
	sub	sp, sp, #512
	ptrue	p0.s
	index	z0.d, #0, #1
	cntd	x9
	ptrue	p1.d
	mov	z1.d, #0x80000000
	movi	v2.2d, #0xffffffffffffffff
	mov	z3.d, x9
	mov	z4.d, #0                        // =0x0
	mov	x12, xzr
	mov	x8, xzr
	mov	x9, #-1                         // =0xffffffffffffffff
	add	x10, sp, #256
	mov	x11, sp
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
	sub	x16, x4, x12
	lsl	x14, x8, #3
	mov	x17, xzr
	lsl	x15, x9, x16
	ldr	x13, [x1, x14]
	ldr	x14, [x3, x14]
	mvn	x15, x15
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z5.s }, p0/z, [x0, x17, lsl #2]
	ld1w	{ z6.s }, p0/z, [x2, x17, lsl #2]
	smax	z5.s, p0/m, z5.s, z6.s
	st1w	{ z5.s }, p0, [x10, x17, lsl #2]
	incw	x17
	cmp	x17, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	mov	x17, xzr
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z5.s }, p0/z, [x0, x17, lsl #2]
	ld1w	{ z6.s }, p0/z, [x10, x17, lsl #2]
	smin	z5.s, p0/m, z5.s, z6.s
	st1w	{ z5.s }, p0, [x11, x17, lsl #2]
	incw	x17
	cmp	x17, #64
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	mov	z6.d, z0.d
	mov	z5.d, z4.d
	mov	x17, xzr
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z7.d }, p1/z, [x11, x17, lsl #2]
	incd	x17
	cmpne	p2.d, p1/z, z7.d, z1.d
	cmp	x17, #64
	mov	z7.d, p2/z, #1                  // =0x1
	lsl	z7.d, p1/m, z7.d, z6.d
	add	z6.d, z6.d, z3.d
	orr	z5.d, z7.d, z5.d
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q6, q7, [sp]
	orv	d5, p1, z5.d
	ldp	q16, q17, [sp, #32]
	cmp	x16, #63
	ldp	q18, q19, [sp, #64]
	add	x16, x7, x12, lsl #2
	add	v6.4s, v6.4s, v2.4s
	add	v7.4s, v7.4s, v2.4s
	csinv	x15, x15, xzr, le
	add	v16.4s, v16.4s, v2.4s
	add	v17.4s, v17.4s, v2.4s
	fmov	x12, d5
	ldp	q5, q20, [sp, #96]
	add	v18.4s, v18.4s, v2.4s
	and	x13, x13, x14
	add	x0, x0, #256
	add	x2, x2, #256
	stp	q6, q7, [x16]
	add	v6.4s, v19.4s, v2.4s
	and	x13, x13, x15
	stp	q16, q17, [x16, #32]
	ldp	q7, q17, [sp, #128]
	add	v5.4s, v5.4s, v2.4s
	add	v16.4s, v20.4s, v2.4s
	and	x12, x13, x12
	str	x12, [x6, x8, lsl #3]
	add	x8, x8, #1
	stp	q18, q6, [x16, #64]
	add	v6.4s, v17.4s, v2.4s
	add	v7.4s, v7.4s, v2.4s
	ldp	q19, q17, [sp, #160]
	lsl	x12, x8, #6
	stp	q5, q16, [x16, #96]
	cmp	x12, x4
	add	v5.4s, v17.4s, v2.4s
	ldp	q16, q17, [sp, #192]
	add	v18.4s, v19.4s, v2.4s
	stp	q7, q6, [x16, #128]
	add	v6.4s, v16.4s, v2.4s
	add	v16.4s, v17.4s, v2.4s
	ldp	q7, q17, [sp, #224]
	stp	q18, q5, [x16, #160]
	add	v5.4s, v7.4s, v2.4s
	add	v7.4s, v17.4s, v2.4s
	stp	q6, q16, [x16, #192]
	stp	q5, q7, [x16, #224]
	b.lt	.LBB0_2
// %bb.9:
	add	sp, sp, #512
	ldr	x29, [sp], #16                  // 8-byte Folded Reload
.LBB0_10:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
