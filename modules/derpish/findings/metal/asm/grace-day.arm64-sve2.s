	.text
	.file	"grace-day-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x4, #1
	b.lt	.LBB0_12
// %bb.1:
	str	x29, [sp, #-16]!                // 8-byte Folded Spill
	sub	sp, sp, #512
	ptrue	p0.s
	mov	x10, #-63802                    // =0xffffffffffff06c6
	index	z0.d, #0, #1
	ptrue	p1.d
	cntd	x9
	mov	z1.d, #0x80000000
	movk	x10, #65525, lsl #16
	movi	v2.2d, #0xffffffffffffffff
	mov	z3.d, x9
	mov	z4.d, #0                        // =0x0
	mov	z5.d, x10
	mov	x12, xzr
	mov	x8, xzr
	mov	x9, #-1                         // =0xffffffffffffffff
	add	x10, sp, #256
	mov	x11, sp
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
	sub	x14, x4, x12
	lsl	x13, x8, #3
	mov	x17, xzr
	lsl	x18, x9, x14
	ldr	x15, [x1, x13]
	ldr	x16, [x3, x13]
	mvn	x13, x18
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z6.s }, p0/z, [x0, x17, lsl #2]
	ld1w	{ z7.s }, p0/z, [x2, x17, lsl #2]
	smax	z6.s, p0/m, z6.s, z7.s
	st1w	{ z6.s }, p0, [x10, x17, lsl #2]
	incw	x17
	cmp	x17, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	mov	x17, xzr
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z6.s }, p0/z, [x0, x17, lsl #2]
	ld1w	{ z7.s }, p0/z, [x10, x17, lsl #2]
	smin	z6.s, p0/m, z6.s, z7.s
	st1w	{ z6.s }, p0, [x11, x17, lsl #2]
	incw	x17
	cmp	x17, #64
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	mov	z7.d, z0.d
	mov	z6.d, z4.d
	mov	x17, xzr
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z16.d }, p1/z, [x11, x17, lsl #2]
	incd	x17
	cmpne	p2.d, p1/z, z16.d, z1.d
	cmp	x17, #64
	mov	z16.d, p2/z, #1                 // =0x1
	lsl	z16.d, p1/m, z16.d, z7.d
	add	z7.d, z7.d, z3.d
	orr	z6.d, z16.d, z6.d
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d6, p1, z6.d
	mov	z7.d, z0.d
	mov	x18, xzr
	fmov	x17, d6
	mov	z6.d, z4.d
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z16.d }, p1/z, [x11, x18, lsl #2]
	incd	x18
	cmpgt	p2.d, p1/z, z16.d, z5.d
	cmp	x18, #64
	mov	z16.d, p2/z, #1                 // =0x1
	lsl	z16.d, p1/m, z16.d, z7.d
	add	z7.d, z7.d, z3.d
	orr	z6.d, z16.d, z6.d
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q7, q16, [sp]
	orv	d6, p1, z6.d
	ldp	q17, q18, [sp, #32]
	cmp	x14, #63
	ldp	q19, q20, [sp, #64]
	add	x14, x7, x12, lsl #2
	add	v7.4s, v7.4s, v2.4s
	add	v16.4s, v16.4s, v2.4s
	csinv	x12, x13, xzr, le
	add	v17.4s, v17.4s, v2.4s
	add	v18.4s, v18.4s, v2.4s
	fmov	x13, d6
	add	v19.4s, v19.4s, v2.4s
	add	v20.4s, v20.4s, v2.4s
	and	x15, x15, x16
	ldp	q21, q6, [sp, #96]
	and	x15, x15, x17
	stp	q7, q16, [x14]
	and	x12, x15, x12
	add	x0, x0, #256
	stp	q17, q18, [x14, #32]
	ldp	q16, q17, [sp, #128]
	add	v7.4s, v21.4s, v2.4s
	add	v6.4s, v6.4s, v2.4s
	stp	q19, q20, [x14, #64]
	ldp	q18, q19, [sp, #160]
	and	x12, x12, x13
	add	v16.4s, v16.4s, v2.4s
	add	v17.4s, v17.4s, v2.4s
	str	x12, [x6, x8, lsl #3]
	add	x8, x8, #1
	add	x2, x2, #256
	stp	q7, q6, [x14, #96]
	add	v6.4s, v19.4s, v2.4s
	add	v18.4s, v18.4s, v2.4s
	ldp	q7, q19, [sp, #192]
	lsl	x12, x8, #6
	stp	q16, q17, [x14, #128]
	cmp	x12, x4
	add	v17.4s, v19.4s, v2.4s
	ldp	q16, q19, [sp, #224]
	add	v7.4s, v7.4s, v2.4s
	stp	q18, q6, [x14, #160]
	add	v6.4s, v16.4s, v2.4s
	add	v16.4s, v19.4s, v2.4s
	stp	q7, q17, [x14, #192]
	stp	q6, q16, [x14, #224]
	b.lt	.LBB0_2
// %bb.11:
	add	sp, sp, #512
	ldr	x29, [sp], #16                  // 8-byte Folded Reload
.LBB0_12:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
