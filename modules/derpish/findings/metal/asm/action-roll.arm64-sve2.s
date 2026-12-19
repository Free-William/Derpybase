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
	sub	sp, sp, #2096
	ldr	x8, [sp, #2208]
	stp	x5, x7, [sp, #32]               // 16-byte Folded Spill
	str	x3, [sp, #24]                   // 8-byte Folded Spill
	cmp	x8, #1
	b.lt	.LBB0_27
// %bb.1:
	index	z0.d, #0, #1
	ldr	x11, [sp, #2232]
	ldr	x10, [sp, #2224]
	ptrue	p0.s
	cntw	x14
	mov	z5.d, #0x7fffffff
	ptrue	p1.d
	stp	x10, x11, [sp, #8]              // 16-byte Folded Spill
	cntd	x10
	movi	v6.4s, #1
	ldr	x13, [sp, #2192]
	mov	z2.d, x10
	mov	z1.d, z0.d
	mov	z3.d, x14
	mov	z4.d, #0                        // =0x0
	mov	z7.d, #1                        // =0x1
	mov	z16.s, #1                       // =0x1
	mov	z17.s, #2                       // =0x2
	ldr	x12, [sp, #2200]
	mov	x24, xzr
	mov	x9, xzr
	incd	z1.d
	add	x15, sp, #1840
	add	x16, sp, #1584
	add	x17, sp, #1328
	add	x18, sp, #1072
	add	x19, sp, #816
	add	x20, sp, #560
	add	x21, sp, #304
	mov	w22, #1                         // =0x1
	add	x23, sp, #48
	mov	x25, x13
	mov	x26, x6
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
                                        //     Child Loop BB0_11 Depth 2
                                        //     Child Loop BB0_13 Depth 2
                                        //     Child Loop BB0_15 Depth 2
                                        //     Child Loop BB0_17 Depth 2
                                        //     Child Loop BB0_19 Depth 2
                                        //     Child Loop BB0_21 Depth 2
                                        //     Child Loop BB0_23 Depth 2
                                        //     Child Loop BB0_25 Depth 2
	sub	x29, x8, x24
	mov	x11, #-1                        // =0xffffffffffffffff
	lsl	x28, x9, #3
	lsl	x3, x11, x29
	ldr	x11, [sp, #24]                  // 8-byte Folded Reload
	mov	x27, xzr
	ldr	x14, [x1, x28]
	mov	x10, xzr
	ldr	x5, [x11, x28]
	ldr	x11, [sp, #32]                  // 8-byte Folded Reload
	mvn	x30, x3
	ldr	x7, [x11, x28]
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x3, x27, #2
	ldr	w11, [x0, x3]
	ldr	w3, [x2, x3]
	cmn	w11, w3
	cset	w11, vc
	lsl	x11, x11, x27
	add	x27, x27, #1
	cmp	x27, #64
	orr	x10, x11, x10
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	cmp	x29, #63
	mov	x3, xzr
	csinv	x27, x30, xzr, le
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z18.s }, p0/z, [x0, x3, lsl #2]
	ld1w	{ z19.s }, p0/z, [x2, x3, lsl #2]
	add	z18.s, z19.s, z18.s
	st1w	{ z18.s }, p0, [x15, x3, lsl #2]
	incw	x3
	cmp	x3, #64
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	mov	x30, xzr
	mov	x29, xzr
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x11, x30, #2
	ldr	w3, [x15, x11]
	ldr	w11, [x4, x11]
	cmn	w3, w11
	cset	w11, vc
	lsl	x11, x11, x30
	add	x30, x30, #1
	cmp	x30, #64
	orr	x29, x11, x29
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	and	x11, x14, x5
	and	x14, x7, x27
	mov	x30, xzr
	and	x11, x11, x14
	and	x14, x11, x10
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z18.s }, p0/z, [x15, x30, lsl #2]
	ld1w	{ z19.s }, p0/z, [x4, x30, lsl #2]
	add	z18.s, z19.s, z18.s
	st1w	{ z18.s }, p0, [x16, x30, lsl #2]
	incw	x30
	cmp	x30, #64
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	mov	x10, xzr
.LBB0_11:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z18.s }, p0/z, [x16, x10, lsl #2]
	smin	z18.s, z18.s, #10
	st1w	{ z18.s }, p0, [x17, x10, lsl #2]
	incw	x10
	cmp	x10, #64
	b.ne	.LBB0_11
// %bb.12:                              //   in Loop: Header=BB0_2 Depth=1
	ldr	x10, [sp, #40]                  // 8-byte Folded Reload
	mov	z19.d, z0.d
	mov	z18.d, z4.d
	mov	x5, xzr
	ldr	x30, [x10, x28]
	add	x10, x6, x24, lsl #2
	ldr	x28, [x12, x28]
.LBB0_13:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z20.d }, p1/z, [x26, x5, lsl #2]
	incd	x5
	cmpne	p2.d, p1/z, z20.d, z5.d
	cmp	x5, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_13
// %bb.14:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q19, q20, [x10]
	orv	d18, p1, z18.d
	ldp	q21, q22, [x10, #32]
	add	x5, x13, x24, lsl #2
	ldp	q23, q24, [x10, #64]
	mov	x7, xzr
	add	v19.4s, v19.4s, v6.4s
	add	v20.4s, v20.4s, v6.4s
	and	x29, x14, x29
	add	v21.4s, v21.4s, v6.4s
	add	v22.4s, v22.4s, v6.4s
	add	v23.4s, v23.4s, v6.4s
	add	v24.4s, v24.4s, v6.4s
	str	q19, [sp, #1072]
	ldp	q19, q25, [x10, #96]
	str	q20, [sp, #1088]
	str	q21, [sp, #1104]
	str	q22, [sp, #1120]
	add	v21.4s, v25.4s, v6.4s
	add	v19.4s, v19.4s, v6.4s
	ldp	q20, q22, [x10, #128]
	str	q23, [sp, #1136]
	ldp	q25, q23, [x10, #160]
	str	q24, [sp, #1152]
	add	v20.4s, v20.4s, v6.4s
	str	q21, [sp, #1184]
	add	v22.4s, v22.4s, v6.4s
	add	v24.4s, v25.4s, v6.4s
	ldp	q25, q21, [x10, #192]
	str	q19, [sp, #1168]
	add	v19.4s, v23.4s, v6.4s
	add	v23.4s, v25.4s, v6.4s
	str	q20, [sp, #1200]
	add	v20.4s, v21.4s, v6.4s
	ldp	q25, q21, [x10, #224]
	str	q22, [sp, #1216]
	str	q19, [sp, #1248]
	fmov	x10, d18
	mov	z18.d, z4.d
	str	q24, [sp, #1232]
	add	v19.4s, v21.4s, v6.4s
	add	v22.4s, v25.4s, v6.4s
	str	q23, [sp, #1264]
	str	q20, [sp, #1280]
	str	q19, [sp, #1312]
	mov	z19.d, z0.d
	str	q22, [sp, #1296]
.LBB0_15:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z20.d }, p1/z, [x25, x7, lsl #2]
	incd	x7
	cmpne	p2.d, p1/z, z20.d, z5.d
	cmp	x7, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_15
// %bb.16:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q19, q20, [x5]
	orv	d18, p1, z18.d
	ldp	q21, q22, [x5, #32]
	mov	x14, xzr
	ldp	q23, q24, [x5, #64]
	and	x30, x30, x10
	add	v19.4s, v19.4s, v6.4s
	add	v20.4s, v20.4s, v6.4s
	add	v21.4s, v21.4s, v6.4s
	add	v22.4s, v22.4s, v6.4s
	add	v23.4s, v23.4s, v6.4s
	add	v24.4s, v24.4s, v6.4s
	stp	q19, q20, [sp, #816]
	ldp	q19, q25, [x5, #96]
	stp	q21, q22, [sp, #848]
	ldp	q20, q22, [x5, #128]
	stp	q23, q24, [sp, #880]
	add	v19.4s, v19.4s, v6.4s
	add	v21.4s, v25.4s, v6.4s
	ldp	q25, q23, [x5, #160]
	add	v20.4s, v20.4s, v6.4s
	add	v22.4s, v22.4s, v6.4s
	add	v24.4s, v25.4s, v6.4s
	stp	q19, q21, [sp, #912]
	add	v19.4s, v23.4s, v6.4s
	ldp	q25, q21, [x5, #192]
	stp	q20, q22, [sp, #944]
	add	v23.4s, v25.4s, v6.4s
	add	v20.4s, v21.4s, v6.4s
	stp	q24, q19, [sp, #976]
	ldp	q25, q21, [x5, #224]
	fmov	x5, d18
	mov	z18.d, z4.d
	add	v19.4s, v21.4s, v6.4s
	add	v22.4s, v25.4s, v6.4s
	stp	q23, q20, [sp, #1008]
	str	q19, [sp, #1056]
	mov	z19.d, z0.d
	str	q22, [sp, #1040]
.LBB0_17:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z20.d }, p1/z, [x17, x14, lsl #2]
	ld1sw	{ z21.d }, p1/z, [x18, x14, lsl #2]
	incd	x14
	cmpge	p2.d, p1/z, z20.d, z21.d
	cmp	x14, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_17
// %bb.18:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d18, p1, z18.d
	mov	z19.d, z0.d
	mov	x14, xzr
	fmov	x10, d18
	mov	z18.d, z4.d
.LBB0_19:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z20.d }, p1/z, [x17, x14, lsl #2]
	ld1sw	{ z21.d }, p1/z, [x19, x14, lsl #2]
	incd	x14
	cmpge	p2.d, p1/z, z20.d, z21.d
	cmp	x14, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_19
// %bb.20:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d18, p1, z18.d
	and	x14, x28, x5
	mov	z19.d, z0.d
	mov	z20.d, z1.d
	mov	x7, xzr
	fmov	x11, d18
	and	x11, x29, x11
	and	x11, x11, x14
	mov	z18.d, x11
.LBB0_21:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z21, z7
	lsl	z21.d, p1/m, z21.d, z19.d
	movprfx	z22, z7
	lsl	z22.d, p1/m, z22.d, z20.d
	add	z19.d, z19.d, z3.d
	and	z22.d, z22.d, z18.d
	and	z21.d, z21.d, z18.d
	add	z20.d, z20.d, z3.d
	cmpeq	p2.d, p1/z, z21.d, #0
	cmpeq	p3.d, p1/z, z22.d, #0
	mov	z21.d, z16.d
	uzp1	p2.s, p2.s, p3.s
	mov	z21.s, p2/m, #2                 // =0x2
	st1w	{ z21.s }, p0, [x20, x7, lsl #2]
	incw	x7
	cmp	x7, #64
	b.ne	.LBB0_21
// %bb.22:                              //   in Loop: Header=BB0_2 Depth=1
	mov	z19.d, z0.d
	mov	z20.d, z1.d
	mov	x5, xzr
.LBB0_23:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z21, z7
	lsl	z21.d, p1/m, z21.d, z19.d
	movprfx	z22, z7
	lsl	z22.d, p1/m, z22.d, z20.d
	add	z19.d, z19.d, z3.d
	and	z22.d, z22.d, z18.d
	and	z21.d, z21.d, z18.d
	add	z20.d, z20.d, z3.d
	cmpeq	p2.d, p1/z, z21.d, #0
	cmpeq	p3.d, p1/z, z22.d, #0
	mov	z21.d, z17.d
	uzp1	p2.s, p2.s, p3.s
	mov	z21.s, p2/m, #3                 // =0x3
	st1w	{ z21.s }, p0, [x21, x5, lsl #2]
	incw	x5
	cmp	x5, #64
	b.ne	.LBB0_23
// %bb.24:                              //   in Loop: Header=BB0_2 Depth=1
	and	x10, x10, x27
	mov	x5, xzr
	and	x10, x10, x30
	and	x10, x10, x29
.LBB0_25:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x11, x22, x5
	tst	x11, x10
	lsl	x11, x5, #2
	add	x5, x5, #1
	csel	x3, x21, x20, eq
	cmp	x5, #64
	ldr	w3, [x3, x11]
	str	w3, [x23, x11]
	b.ne	.LBB0_25
// %bb.26:                              //   in Loop: Header=BB0_2 Depth=1
	and	x11, x14, x29
	ldp	x14, x10, [sp, #8]              // 16-byte Folded Reload
	ldp	q18, q19, [sp, #48]
	and	x11, x11, x30
	add	x2, x2, #256
	add	x0, x0, #256
	add	x4, x4, #256
	add	x10, x10, x24, lsl #2
	str	x11, [x14, x9, lsl #3]
	add	x9, x9, #1
	lsl	x24, x9, #6
	add	x26, x26, #256
	add	x25, x25, #256
	stp	q18, q19, [x10]
	ldp	q20, q18, [sp, #80]
	cmp	x24, x8
	stp	q20, q18, [x10, #32]
	ldp	q19, q18, [sp, #112]
	stp	q19, q18, [x10, #64]
	ldp	q20, q18, [sp, #144]
	stp	q20, q18, [x10, #96]
	ldp	q19, q18, [sp, #176]
	stp	q19, q18, [x10, #128]
	ldp	q20, q18, [sp, #208]
	stp	q20, q18, [x10, #160]
	ldp	q19, q18, [sp, #240]
	stp	q19, q18, [x10, #192]
	ldp	q20, q18, [sp, #272]
	stp	q20, q18, [x10, #224]
	b.lt	.LBB0_2
.LBB0_27:
	add	sp, sp, #2096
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
