	.text
	.file	"always-counts-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x8, x2, #1
	b.lt	.LBB0_6
// %bb.1:
	lsr	x9, x8, #6
	cntw	x8
	mov	w10, #8                         // =0x8
	cmp	x8, #8
	add	x11, x9, #1
	csel	x10, x8, x10, hi
	cmp	x11, x10
	b.lo	.LBB0_3
// %bb.2:
	rdvl	x10, #2
	sub	x12, x3, x4
	cmp	x12, x10
	b.hs	.LBB0_7
.LBB0_3:
	mov	x10, xzr
	mov	x8, xzr
.LBB0_4:
	lsl	x12, x8, #3
	sub	x9, x9, x8
	mov	x13, #-1                        // =0xffffffffffffffff
	add	x9, x9, #1
	add	x11, x4, x12
	add	x12, x3, x12
.LBB0_5:                                // =>This Inner Loop Header: Depth=1
	sub	x10, x2, x10
	add	x8, x8, #1
	lsl	x14, x13, x10
	cmp	x10, #63
	lsl	x10, x8, #6
	csinv	x14, x13, x14, gt
	subs	x9, x9, #1
	str	x14, [x11], #8
	str	x14, [x12], #8
	b.ne	.LBB0_5
.LBB0_6:
	ret
.LBB0_7:
	ptrue	p0.d
	mov	w10, #64                        // =0x40
	neg	x8, x8
	rdvl	x13, #8
	index	z4.d, #0, x10
	and	x8, x11, x8
	mov	z0.d, x13
	mov	z1.d, x2
	mov	z2.d, #63                       // =0x3f
	mov	z3.d, #-1                       // =0xffffffffffffffff
	lsl	x10, x8, #6
	mov	x12, xzr
	addvl	x13, x4, #1
	addvl	x14, x3, #1
.LBB0_8:                                // =>This Inner Loop Header: Depth=1
	add	z5.d, z4.d, z0.d
	sub	z4.d, z1.d, z4.d
	movprfx	z7, z3
	lsl	z7.d, p0/m, z7.d, z4.d
	sub	z6.d, z1.d, z5.d
	movprfx	z16, z3
	lsl	z16.d, p0/m, z16.d, z6.d
	cmpgt	p1.d, p0/z, z4.d, z2.d
	eor	z4.d, z7.d, z3.d
	cmpgt	p2.d, p0/z, z6.d, z2.d
	eor	z6.d, z16.d, z3.d
	mov	z4.d, p1/m, #-1                 // =0xffffffffffffffff
	mov	z6.d, p2/m, #-1                 // =0xffffffffffffffff
	st1d	{ z4.d }, p0, [x4, x12, lsl #3]
	st1d	{ z6.d }, p0, [x13, x12, lsl #3]
	st1d	{ z4.d }, p0, [x3, x12, lsl #3]
	add	z4.d, z5.d, z0.d
	st1d	{ z6.d }, p0, [x14, x12, lsl #3]
	incw	x12
	cmp	x8, x12
	b.ne	.LBB0_8
// %bb.9:
	cmp	x11, x8
	b.ne	.LBB0_4
	b	.LBB0_6
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
