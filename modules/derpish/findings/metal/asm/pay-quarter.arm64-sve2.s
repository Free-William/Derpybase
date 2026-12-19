	.text
	.file	"pay-quarter-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x2, #1
	b.lt	.LBB0_6
// %bb.1:
	sub	sp, sp, #304
	mov	w9, #64108                      // =0xfa6c
	mov	w10, #1427                      // =0x593
	ptrue	p0.s
	movk	w9, #10, lsl #16
	movk	w10, #65525, lsl #16
	mov	z19.s, #5                       // =0x5
	mov	z0.s, w9
	mov	w9, #49084                      // =0xbfbc
	mov	z1.s, w10
	movk	w9, #8, lsl #16
	mov	w10, #1725                      // =0x6bd
	mov	z20.s, #2                       // =0x2
	mov	z2.s, w9
	mov	w9, #50511                      // =0xc54f
	movk	w10, #14699, lsl #16
	movk	w9, #65533, lsl #16
	mov	z3.s, w10
	mov	w10, #33275                     // =0x81fb
	mov	z4.s, w9
	mov	w9, #1615                       // =0x64f
	movk	w10, #58796, lsl #16
	movk	w9, #19571, lsl #16
	mov	z6.s, w10
	mov	w10, #-365                      // =0xfffffe93
	mov	z5.s, w9
	mov	w9, #32261                      // =0x7e05
	mov	z17.s, w10
	movk	w9, #6739, lsl #16
	mov	z23.s, #-9                      // =0xfffffffffffffff7
	mov	z25.s, #1                       // =0x1
	mov	z7.s, w9
	mov	w9, #63921                      // =0xf9b1
	mov	z26.s, #12                      // =0xc
	movk	w9, #45964, lsl #16
	mov	z27.s, #-1                      // =0xffffffffffffffff
	mov	x11, xzr
	mov	z16.s, w9
	mov	w9, #39257                      // =0x9959
	mov	x8, xzr
	movk	w9, #1838, lsl #16
	mov	x10, sp
	str	d12, [sp, #256]                 // 8-byte Folded Spill
	mov	z18.s, w9
	mov	w9, #32983                      // =0x80d7
	stp	d11, d10, [sp, #264]            // 16-byte Folded Spill
	movk	w9, #54827, lsl #16
	stp	d9, d8, [sp, #280]              // 16-byte Folded Spill
	mov	z21.s, w9
	mov	w9, #306                        // =0x132
	str	x29, [sp, #296]                 // 8-byte Folded Spill
	mov	z22.s, w9
	mov	w9, #400                        // =0x190
	mov	z24.s, w9
	mov	w9, #21846                      // =0x5556
	movk	w9, #21845, lsl #16
	mov	z28.s, w9
	mov	x9, #-1                         // =0xffffffffffffffff
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x15, x2, x11
	ldr	x12, [x1, x8, lsl #3]
	mov	x13, xzr
	lsl	x14, x9, x15
	mvn	x14, x14
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z29.s }, p0/z, [x0, x13, lsl #2]
	add	z30.s, z29.s, z0.s
	cmpgt	p1.s, p0/z, z29.s, z1.s
	add	z29.s, z29.s, z2.s
	mov	z29.s, p1/m, z30.s
	smulh	z29.s, z29.s, z3.s
	asr	z31.s, z29.s, #15
	usra	z31.s, z29.s, #31
	movprfx	z29, z30
	mla	z29.s, p0/m, z31.s, z4.s
	smulh	z30.s, z29.s, z5.s
	smulh	z8.s, z29.s, z6.s
	smulh	z9.s, z29.s, z7.s
	sub	z30.s, z30.s, z29.s
	add	z8.s, z8.s, z29.s
	sub	z9.s, z9.s, z29.s
	asr	z10.s, z30.s, #10
	asr	z11.s, z8.s, #15
	asr	z12.s, z9.s, #17
	usra	z10.s, z30.s, #31
	usra	z11.s, z8.s, #31
	usra	z12.s, z9.s, #31
	add	z30.s, z10.s, z29.s
	add	z8.s, z11.s, z12.s
	add	z30.s, z30.s, z8.s
	smulh	z8.s, z30.s, z5.s
	smulh	z9.s, z30.s, z18.s
	smulh	z10.s, z30.s, z16.s
	sub	z8.s, z8.s, z30.s
	asr	z11.s, z9.s, #10
	add	z30.s, z10.s, z30.s
	usra	z11.s, z9.s, #31
	asr	z9.s, z8.s, #10
	usra	z9.s, z8.s, #31
	asr	z8.s, z30.s, #8
	add	z29.s, z29.s, z11.s
	usra	z8.s, z30.s, #31
	add	z29.s, z9.s, z29.s
	mla	z29.s, p0/m, z8.s, z17.s
	movprfx	z30, z20
	mla	z30.s, p0/m, z29.s, z19.s
	smulh	z9.s, z30.s, z21.s
	add	z30.s, z9.s, z30.s
	cmpgt	p1.s, p0/z, z22.s, z29.s
	mov	z29.d, z23.d
	asr	z9.s, z30.s, #7
	mov	z29.s, p1/m, #3                 // =0x3
	usra	z9.s, z30.s, #31
	movprfx	z30, z8
	mla	z30.s, p0/m, z31.s, z24.s
	add	z29.s, z9.s, z29.s
	cmplt	p1.s, p0/z, z29.s, #3
	add	z30.s, p1/m, z30.s, z25.s
	mla	z29.s, p0/m, z30.s, z26.s
	add	z29.s, z29.s, z27.s
	movprfx	z30, z29
	sdiv	z30.s, p0/m, z30.s, z26.s
	mls	z29.s, p0/m, z30.s, z26.s
	sxtb	z29.s, p0/m, z29.s
	smulh	z29.s, z29.s, z28.s
	usra	z29.s, z29.s, #31
	sxtb	z29.s, p0/m, z29.s
	adr	z29.s, [z29.s, z30.s, lsl #2]
	st1w	{ z29.s }, p0, [x10, x13, lsl #2]
	incw	x13
	cmp	x13, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q29, q30, [sp]
	add	x13, x5, x11, lsl #2
	cmp	x15, #63
	add	x0, x0, #256
	csinv	x11, x14, xzr, le
	stp	q29, q30, [x13]
	ldp	q31, q29, [sp, #32]
	and	x11, x12, x11
	str	x11, [x4, x8, lsl #3]
	add	x8, x8, #1
	lsl	x11, x8, #6
	stp	q31, q29, [x13, #32]
	ldp	q30, q29, [sp, #64]
	cmp	x11, x2
	stp	q30, q29, [x13, #64]
	ldp	q31, q29, [sp, #96]
	stp	q31, q29, [x13, #96]
	ldp	q30, q29, [sp, #128]
	stp	q30, q29, [x13, #128]
	ldp	q31, q29, [sp, #160]
	stp	q31, q29, [x13, #160]
	ldp	q30, q29, [sp, #192]
	stp	q30, q29, [x13, #192]
	ldp	q31, q29, [sp, #224]
	stp	q31, q29, [x13, #224]
	b.lt	.LBB0_2
// %bb.5:
	ldp	d9, d8, [sp, #280]              // 16-byte Folded Reload
	ldr	x29, [sp, #296]                 // 8-byte Folded Reload
	ldp	d11, d10, [sp, #264]            // 16-byte Folded Reload
	ldr	d12, [sp, #256]                 // 8-byte Folded Reload
	add	sp, sp, #304
.LBB0_6:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
