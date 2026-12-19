	.text
	.file	"pay-month-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x2, #1
	b.lt	.LBB0_6
// %bb.1:
	sub	sp, sp, #288
	mov	w9, #64108                      // =0xfa6c
	mov	w10, #49084                     // =0xbfbc
	ptrue	p0.s
	movk	w9, #10, lsl #16
	movk	w10, #8, lsl #16
	mov	z18.s, #5                       // =0x5
	mov	z0.s, w9
	mov	w9, #1725                       // =0x6bd
	mov	z1.s, w10
	movk	w9, #14699, lsl #16
	mov	w10, #50511                     // =0xc54f
	mov	z19.s, #2                       // =0x2
	mov	z2.s, w9
	mov	w9, #1615                       // =0x64f
	movk	w10, #65533, lsl #16
	movk	w9, #19571, lsl #16
	mov	z3.s, w10
	mov	w10, #32261                     // =0x7e05
	mov	z4.s, w9
	mov	w9, #33275                      // =0x81fb
	movk	w10, #6739, lsl #16
	movk	w9, #58796, lsl #16
	mov	z6.s, w10
	mov	w10, #39257                     // =0x9959
	mov	z5.s, w9
	mov	w9, #63921                      // =0xf9b1
	movk	w10, #1838, lsl #16
	movk	w9, #45964, lsl #16
	mov	z17.s, w10
	mov	w10, #400                       // =0x190
	mov	z7.s, w9
	mov	w9, #-365                       // =0xfffffe93
	mov	z22.s, #-9                      // =0xfffffffffffffff7
	mov	z16.s, w9
	mov	w9, #32983                      // =0x80d7
	mov	z23.s, w10
	movk	w9, #54827, lsl #16
	mov	z24.s, #1                       // =0x1
	mov	z25.s, #12                      // =0xc
	mov	z20.s, w9
	mov	w9, #306                        // =0x132
	mov	z26.s, #-1                      // =0xffffffffffffffff
	mov	z21.s, w9
	mov	x11, xzr
	mov	x8, xzr
	mov	x9, #-1                         // =0xffffffffffffffff
	mov	x10, sp
	str	d10, [sp, #256]                 // 8-byte Folded Spill
	stp	d9, d8, [sp, #264]              // 16-byte Folded Spill
	str	x29, [sp, #280]                 // 8-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x15, x2, x11
	ldr	x12, [x1, x8, lsl #3]
	mov	x13, xzr
	lsl	x14, x9, x15
	mvn	x14, x14
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z27.s }, p0/z, [x0, x13, lsl #2]
	add	z28.s, z27.s, z0.s
	add	z27.s, z27.s, z1.s
	cmplt	p1.s, p0/z, z28.s, #0
	sel	z27.s, p1, z27.s, z28.s
	smulh	z27.s, z27.s, z2.s
	asr	z29.s, z27.s, #15
	usra	z29.s, z27.s, #31
	movprfx	z27, z28
	mla	z27.s, p0/m, z29.s, z3.s
	smulh	z28.s, z27.s, z4.s
	smulh	z30.s, z27.s, z5.s
	smulh	z31.s, z27.s, z6.s
	sub	z28.s, z28.s, z27.s
	add	z30.s, z30.s, z27.s
	sub	z31.s, z31.s, z27.s
	asr	z8.s, z28.s, #10
	asr	z9.s, z30.s, #15
	asr	z10.s, z31.s, #17
	usra	z8.s, z28.s, #31
	usra	z9.s, z30.s, #31
	usra	z10.s, z31.s, #31
	add	z28.s, z8.s, z27.s
	add	z30.s, z9.s, z10.s
	add	z28.s, z28.s, z30.s
	smulh	z30.s, z28.s, z4.s
	smulh	z31.s, z28.s, z17.s
	smulh	z8.s, z28.s, z7.s
	sub	z30.s, z30.s, z28.s
	asr	z9.s, z31.s, #10
	add	z28.s, z8.s, z28.s
	usra	z9.s, z31.s, #31
	asr	z31.s, z30.s, #10
	usra	z31.s, z30.s, #31
	asr	z30.s, z28.s, #8
	add	z27.s, z27.s, z9.s
	usra	z30.s, z28.s, #31
	add	z27.s, z31.s, z27.s
	mla	z27.s, p0/m, z30.s, z16.s
	movprfx	z28, z19
	mla	z28.s, p0/m, z27.s, z18.s
	smulh	z31.s, z28.s, z20.s
	add	z28.s, z31.s, z28.s
	cmpgt	p1.s, p0/z, z21.s, z27.s
	mov	z27.d, z22.d
	asr	z31.s, z28.s, #7
	mov	z27.s, p1/m, #3                 // =0x3
	usra	z31.s, z28.s, #31
	movprfx	z28, z30
	mla	z28.s, p0/m, z29.s, z23.s
	add	z27.s, z31.s, z27.s
	cmplt	p1.s, p0/z, z27.s, #3
	add	z28.s, p1/m, z28.s, z24.s
	mla	z27.s, p0/m, z28.s, z25.s
	add	z27.s, z27.s, z26.s
	st1w	{ z27.s }, p0, [x10, x13, lsl #2]
	incw	x13
	cmp	x13, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q27, q28, [sp]
	add	x13, x5, x11, lsl #2
	cmp	x15, #63
	add	x0, x0, #256
	csinv	x11, x14, xzr, le
	stp	q27, q28, [x13]
	ldp	q29, q27, [sp, #32]
	and	x11, x12, x11
	str	x11, [x4, x8, lsl #3]
	add	x8, x8, #1
	lsl	x11, x8, #6
	stp	q29, q27, [x13, #32]
	ldp	q28, q27, [sp, #64]
	cmp	x11, x2
	stp	q28, q27, [x13, #64]
	ldp	q29, q27, [sp, #96]
	stp	q29, q27, [x13, #96]
	ldp	q28, q27, [sp, #128]
	stp	q28, q27, [x13, #128]
	ldp	q29, q27, [sp, #160]
	stp	q29, q27, [x13, #160]
	ldp	q28, q27, [sp, #192]
	stp	q28, q27, [x13, #192]
	ldp	q29, q27, [sp, #224]
	stp	q29, q27, [x13, #224]
	b.lt	.LBB0_2
// %bb.5:
	ldp	d9, d8, [sp, #264]              // 16-byte Folded Reload
	ldr	x29, [sp, #280]                 // 8-byte Folded Reload
	ldr	d10, [sp, #256]                 // 8-byte Folded Reload
	add	sp, sp, #288
.LBB0_6:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
