	.text
	.file	"action-roll-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	stp	x29, x30, [sp, #-96]!           // 16-byte Folded Spill
	stp	x28, x27, [sp, #16]             // 16-byte Folded Spill
	stp	x26, x25, [sp, #32]             // 16-byte Folded Spill
	stp	x24, x23, [sp, #48]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #64]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #80]             // 16-byte Folded Spill
	sub	sp, sp, #2064
	ldr	x8, [sp, #2176]
	str	x7, [sp, #8]                    // 8-byte Folded Spill
	cmp	x8, #1
	b.lt	.LBB0_19
// %bb.1:
	index	z0.d, #0, #1
	ptrue	p0.s
	cntd	x10
	ptrue	p1.d
	cntw	x14
	movi	v4.4s, #1
	mov	z2.d, x10
	mov	z3.d, x14
	mov	z5.d, #0                        // =0x0
	mov	z6.d, #1                        // =0x1
	mov	z7.s, #1                        // =0x1
	ldr	x7, [sp, #2200]
	mov	z1.d, z0.d
	mov	z16.s, #2                       // =0x2
	ldr	x11, [sp, #2192]
	ldr	x12, [sp, #2168]
	ldr	x13, [sp, #2160]
	mov	x24, xzr
	mov	x9, xzr
	add	x15, sp, #1808
	add	x16, sp, #1552
	incd	z1.d
	add	x17, sp, #1296
	add	x18, sp, #1040
	add	x19, sp, #784
	add	x20, sp, #528
	add	x21, sp, #272
	mov	w22, #1                         // =0x1
	add	x23, sp, #16
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
                                        //     Child Loop BB0_11 Depth 2
                                        //     Child Loop BB0_13 Depth 2
                                        //     Child Loop BB0_15 Depth 2
                                        //     Child Loop BB0_17 Depth 2
	sub	x28, x8, x24
	lsl	x27, x9, #3
	mov	x10, #-1                        // =0xffffffffffffffff
	lsl	x10, x10, x28
	mov	x26, xzr
	ldr	x29, [x1, x27]
	ldr	x30, [x3, x27]
	ldr	x25, [x5, x27]
	mvn	x10, x10
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x0, x26, lsl #2]
	ld1w	{ z18.s }, p0/z, [x2, x26, lsl #2]
	add	z17.s, z18.s, z17.s
	st1w	{ z17.s }, p0, [x15, x26, lsl #2]
	incw	x26
	cmp	x26, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	cmp	x28, #63
	and	x26, x29, x30
	mov	x14, xzr
	csinv	x10, x10, xzr, le
	and	x26, x26, x10
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x15, x14, lsl #2]
	ld1w	{ z18.s }, p0/z, [x4, x14, lsl #2]
	add	z17.s, z18.s, z17.s
	st1w	{ z17.s }, p0, [x16, x14, lsl #2]
	incw	x14
	cmp	x14, #64
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	mov	x10, xzr
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x16, x10, lsl #2]
	smin	z17.s, z17.s, #10
	st1w	{ z17.s }, p0, [x17, x10, lsl #2]
	incw	x10
	cmp	x10, #64
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	lsl	x29, x24, #2
	ldr	x10, [sp, #8]                   // 8-byte Folded Reload
	mov	x28, xzr
	add	x30, x6, x29
	add	x29, x13, x29
	ldp	q17, q18, [x30]
	ldp	q19, q20, [x30, #32]
	ldp	q21, q22, [x30, #64]
	add	v17.4s, v17.4s, v4.4s
	add	v18.4s, v18.4s, v4.4s
	add	v19.4s, v19.4s, v4.4s
	add	v20.4s, v20.4s, v4.4s
	add	v21.4s, v21.4s, v4.4s
	add	v22.4s, v22.4s, v4.4s
	str	q17, [sp, #1040]
	ldp	q17, q23, [x30, #96]
	str	q18, [sp, #1056]
	str	q19, [sp, #1072]
	ldp	q18, q19, [x30, #128]
	add	v17.4s, v17.4s, v4.4s
	str	q20, [sp, #1088]
	add	v23.4s, v23.4s, v4.4s
	str	q21, [sp, #1104]
	ldp	q20, q21, [x30, #160]
	add	v18.4s, v18.4s, v4.4s
	add	v19.4s, v19.4s, v4.4s
	str	q22, [sp, #1120]
	str	q17, [sp, #1136]
	add	v17.4s, v20.4s, v4.4s
	add	v21.4s, v21.4s, v4.4s
	ldp	q20, q22, [x30, #192]
	str	q23, [sp, #1152]
	str	q18, [sp, #1168]
	str	q19, [sp, #1184]
	add	v18.4s, v20.4s, v4.4s
	add	v20.4s, v22.4s, v4.4s
	str	q21, [sp, #1216]
	ldp	q19, q22, [x30, #224]
	str	q17, [sp, #1200]
	ldp	q23, q21, [x29]
	add	v19.4s, v19.4s, v4.4s
	add	v17.4s, v22.4s, v4.4s
	str	q20, [sp, #1248]
	add	v22.4s, v23.4s, v4.4s
	ldp	q23, q20, [x29, #32]
	str	q18, [sp, #1232]
	add	v18.4s, v21.4s, v4.4s
	add	v21.4s, v23.4s, v4.4s
	str	q19, [sp, #1264]
	ldp	q23, q19, [x29, #64]
	str	q17, [sp, #1280]
	add	v17.4s, v20.4s, v4.4s
	stp	q22, q18, [sp, #784]
	add	v20.4s, v23.4s, v4.4s
	add	v18.4s, v19.4s, v4.4s
	ldp	q23, q19, [x29, #96]
	stp	q21, q17, [sp, #816]
	add	v22.4s, v23.4s, v4.4s
	add	v17.4s, v19.4s, v4.4s
	stp	q20, q18, [sp, #848]
	ldp	q23, q19, [x29, #128]
	add	v21.4s, v23.4s, v4.4s
	add	v18.4s, v19.4s, v4.4s
	stp	q22, q17, [sp, #880]
	ldp	q23, q19, [x29, #160]
	add	v20.4s, v23.4s, v4.4s
	add	v17.4s, v19.4s, v4.4s
	stp	q21, q18, [sp, #912]
	ldp	q23, q19, [x29, #192]
	add	v22.4s, v23.4s, v4.4s
	add	v18.4s, v19.4s, v4.4s
	stp	q20, q17, [sp, #944]
	ldp	q23, q19, [x29, #224]
	ldr	x29, [x10, x27]
	ldr	x27, [x12, x27]
	add	v21.4s, v23.4s, v4.4s
	add	v17.4s, v19.4s, v4.4s
	stp	q22, q18, [sp, #976]
	mov	z18.d, z0.d
	stp	q21, q17, [sp, #1008]
	mov	z17.d, z5.d
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z19.d }, p1/z, [x17, x28, lsl #2]
	ld1sw	{ z20.d }, p1/z, [x18, x28, lsl #2]
	incd	x28
	cmpge	p2.d, p1/z, z19.d, z20.d
	cmp	x28, #64
	mov	z19.d, p2/z, #1                 // =0x1
	lsl	z19.d, p1/m, z19.d, z18.d
	add	z18.d, z18.d, z2.d
	orr	z17.d, z19.d, z17.d
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d17, p1, z17.d
	mov	z18.d, z0.d
	mov	x30, xzr
	fmov	x28, d17
	mov	z17.d, z5.d
.LBB0_11:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z19.d }, p1/z, [x17, x30, lsl #2]
	ld1sw	{ z20.d }, p1/z, [x19, x30, lsl #2]
	incd	x30
	cmpge	p2.d, p1/z, z19.d, z20.d
	cmp	x30, #64
	mov	z19.d, p2/z, #1                 // =0x1
	lsl	z19.d, p1/m, z19.d, z18.d
	add	z18.d, z18.d, z2.d
	orr	z17.d, z19.d, z17.d
	b.ne	.LBB0_11
// %bb.12:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d17, p1, z17.d
	and	x25, x26, x25
	mov	z18.d, z0.d
	mov	z19.d, z1.d
	mov	x30, xzr
	fmov	x10, d17
	and	x10, x25, x10
	and	x10, x10, x27
	mov	z17.d, x10
.LBB0_13:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z20, z6
	lsl	z20.d, p1/m, z20.d, z18.d
	movprfx	z21, z6
	lsl	z21.d, p1/m, z21.d, z19.d
	add	z18.d, z18.d, z3.d
	and	z21.d, z21.d, z17.d
	and	z20.d, z20.d, z17.d
	add	z19.d, z19.d, z3.d
	cmpeq	p2.d, p1/z, z20.d, #0
	cmpeq	p3.d, p1/z, z21.d, #0
	mov	z20.d, z7.d
	uzp1	p2.s, p2.s, p3.s
	mov	z20.s, p2/m, #2                 // =0x2
	st1w	{ z20.s }, p0, [x20, x30, lsl #2]
	incw	x30
	cmp	x30, #64
	b.ne	.LBB0_13
// %bb.14:                              //   in Loop: Header=BB0_2 Depth=1
	mov	z18.d, z0.d
	mov	z19.d, z1.d
	mov	x26, xzr
.LBB0_15:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z20, z6
	lsl	z20.d, p1/m, z20.d, z18.d
	movprfx	z21, z6
	lsl	z21.d, p1/m, z21.d, z19.d
	add	z18.d, z18.d, z3.d
	and	z21.d, z21.d, z17.d
	and	z20.d, z20.d, z17.d
	add	z19.d, z19.d, z3.d
	cmpeq	p2.d, p1/z, z20.d, #0
	cmpeq	p3.d, p1/z, z21.d, #0
	mov	z20.d, z16.d
	uzp1	p2.s, p2.s, p3.s
	mov	z20.s, p2/m, #3                 // =0x3
	st1w	{ z20.s }, p0, [x21, x26, lsl #2]
	incw	x26
	cmp	x26, #64
	b.ne	.LBB0_15
// %bb.16:                              //   in Loop: Header=BB0_2 Depth=1
	and	x10, x28, x25
	mov	x30, xzr
	and	x26, x29, x25
	and	x10, x10, x29
.LBB0_17:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x14, x22, x30
	tst	x14, x10
	lsl	x14, x30, #2
	add	x30, x30, #1
	csel	x25, x21, x20, eq
	cmp	x30, #64
	ldr	w25, [x25, x14]
	str	w25, [x23, x14]
	b.ne	.LBB0_17
// %bb.18:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q17, q18, [sp, #16]
	add	x25, x7, x24, lsl #2
	and	x10, x26, x27
	str	x10, [x11, x9, lsl #3]
	add	x9, x9, #1
	lsl	x24, x9, #6
	add	x0, x0, #256
	add	x2, x2, #256
	stp	q17, q18, [x25]
	ldp	q19, q17, [sp, #48]
	cmp	x24, x8
	add	x4, x4, #256
	stp	q19, q17, [x25, #32]
	ldp	q18, q17, [sp, #80]
	stp	q18, q17, [x25, #64]
	ldp	q19, q17, [sp, #112]
	stp	q19, q17, [x25, #96]
	ldp	q18, q17, [sp, #144]
	stp	q18, q17, [x25, #128]
	ldp	q19, q17, [sp, #176]
	stp	q19, q17, [x25, #160]
	ldp	q18, q17, [sp, #208]
	stp	q18, q17, [x25, #192]
	ldp	q19, q17, [sp, #240]
	stp	q19, q17, [x25, #224]
	b.lt	.LBB0_2
.LBB0_19:
	add	sp, sp, #2064
	ldp	x20, x19, [sp, #80]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #64]             // 16-byte Folded Reload
	ldp	x24, x23, [sp, #48]             // 16-byte Folded Reload
	ldp	x26, x25, [sp, #32]             // 16-byte Folded Reload
	ldp	x28, x27, [sp, #16]             // 16-byte Folded Reload
	ldp	x29, x30, [sp], #96             // 16-byte Folded Reload
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
