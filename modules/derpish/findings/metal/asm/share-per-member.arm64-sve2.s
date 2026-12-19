	.text
	.file	"share-per-member-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x6, #1
	b.lt	.LBB0_12
// %bb.1:
	str	x29, [sp, #-48]!                // 8-byte Folded Spill
	stp	x22, x21, [sp, #16]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #32]             // 16-byte Folded Spill
	sub	sp, sp, #512
	ptrue	p0.s
	cntd	x9
	index	z0.d, #0, #1
	ptrue	p1.d
	mov	z3.d, #0x80000000
	mov	z4.d, #0xffffffff
	mov	z5.s, #0x80000000
	mov	z1.d, x9
	ldr	x9, [sp, #568]
	mov	z2.d, #0                        // =0x0
	mov	z6.d, #1                        // =0x1
	ldr	x10, [sp, #560]
	mov	z7.s, #0                        // =0x0
	mov	z16.s, #1                       // =0x1
	mov	x14, xzr
	mov	x8, xzr
	mov	x11, #-1                        // =0xffffffffffffffff
	add	x12, sp, #256
	mov	x13, sp
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
	sub	x19, x6, x14
	lsl	x18, x8, #3
	mov	x7, xzr
	lsl	x20, x11, x19
	mov	x15, xzr
	ldr	x16, [x1, x18]
	ldr	x17, [x3, x18]
	ldr	x18, [x5, x18]
	mvn	x20, x20
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x21, x7, #2
	ldrsw	x22, [x0, x21]
	ldrsw	x21, [x2, x21]
	smull	x21, w22, w21
	cmp	x21, w21, sxtw
	cset	w21, eq
	lsl	x21, x21, x7
	add	x7, x7, #1
	cmp	x7, #64
	orr	x15, x21, x15
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	cmp	x19, #63
	mov	x21, xzr
	csinv	x7, x20, xzr, le
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x0, x21, lsl #2]
	ld1w	{ z18.s }, p0/z, [x2, x21, lsl #2]
	mul	z17.s, z18.s, z17.s
	st1w	{ z17.s }, p0, [x12, x21, lsl #2]
	incw	x21
	cmp	x21, #64
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	mov	z18.d, z0.d
	mov	z17.d, z2.d
	mov	x19, xzr
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z19.d }, p1/z, [x12, x19, lsl #2]
	ld1w	{ z21.d }, p1/z, [x4, x19, lsl #2]
	incd	x19
	mov	z20.d, z19.d
	cmpne	p3.d, p1/z, z21.d, z4.d
	and	z20.d, z20.d, #0xffffffff
	cmpne	p2.d, p1/z, z20.d, z3.d
	sel	p2.b, p2, p2.b, p3.b
	cmpne	p2.d, p2/z, z21.d, #0
	sel	z20.d, p2, z21.d, z6.d
	sxtw	z20.d, p1/m, z20.d
	movprfx	z21, z19
	sdiv	z21.d, p1/m, z21.d, z20.d
	mls	z19.d, p1/m, z21.d, z20.d
	cmpeq	p2.d, p2/z, z19.d, #0
	cmp	x19, #64
	mov	z19.d, p2/z, #1                 // =0x1
	lsl	z19.d, p1/m, z19.d, z18.d
	add	z18.d, z18.d, z1.d
	orr	z17.d, z19.d, z17.d
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d17, p1, z17.d
	and	x7, x16, x7
	and	x17, x17, x18
	mov	x19, xzr
	and	x17, x7, x17
	fmov	x16, d17
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x12, x19, lsl #2]
	ld1w	{ z18.s }, p0/z, [x4, x19, lsl #2]
	cmpeq	p2.s, p0/z, z17.s, z5.s
	cmpne	p3.s, p0/z, z18.s, #0
	cmpeq	p2.s, p2/z, z18.s, #-1
	bic	p4.b, p3/z, p3.b, p2.b
	sel	z19.s, p4, z18.s, z16.s
	movprfx	z20, z17
	sdiv	z20.s, p0/m, z20.s, z19.s
	msb	z19.s, p0/m, z20.s, z17.s
	cmpeq	p5.s, p4/z, z19.s, #0
	sel	z18.s, p5, z18.s, z16.s
	cmpne	p5.s, p0/z, z19.s, #0
	sdiv	z17.s, p0/m, z17.s, z18.s
	mov	p5.b, p2/m, p2.b
	mov	p2.b, p4/m, p5.b
	mov	z17.s, p2/m, #0                 // =0x0
	sel	z17.s, p3, z17.s, z7.s
	st1w	{ z17.s }, p0, [x13, x19, lsl #2]
	incw	x19
	cmp	x19, #64
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q17, q18, [sp]
	and	x17, x17, x16
	add	x16, x9, x14, lsl #2
	and	x14, x17, x15
	str	x14, [x10, x8, lsl #3]
	add	x8, x8, #1
	add	x2, x2, #256
	add	x0, x0, #256
	stp	q17, q18, [x16]
	ldp	q19, q17, [sp, #32]
	lsl	x14, x8, #6
	add	x4, x4, #256
	stp	q19, q17, [x16, #32]
	ldp	q18, q17, [sp, #64]
	cmp	x14, x6
	stp	q18, q17, [x16, #64]
	ldp	q19, q17, [sp, #96]
	stp	q19, q17, [x16, #96]
	ldp	q18, q17, [sp, #128]
	stp	q18, q17, [x16, #128]
	ldp	q19, q17, [sp, #160]
	stp	q19, q17, [x16, #160]
	ldp	q18, q17, [sp, #192]
	stp	q18, q17, [x16, #192]
	ldp	q19, q17, [sp, #224]
	stp	q19, q17, [x16, #224]
	b.lt	.LBB0_2
// %bb.11:
	add	sp, sp, #512
	ldp	x20, x19, [sp, #32]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #16]             // 16-byte Folded Reload
	ldr	x29, [sp], #48                  // 8-byte Folded Reload
.LBB0_12:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
