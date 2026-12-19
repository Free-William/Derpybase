	.text
	.file	"share-per-member-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x6, #1
	b.lt	.LBB0_19
// %bb.1:
	stp	x29, x27, [sp, #-80]!           // 16-byte Folded Spill
	stp	x26, x25, [sp, #16]             // 16-byte Folded Spill
	stp	x24, x23, [sp, #32]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #48]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #64]             // 16-byte Folded Spill
	sub	sp, sp, #512
	ldr	x9, [sp, #600]
	ldr	x10, [sp, #592]
	mov	x17, xzr
	mov	x8, xzr
	mov	x11, #-1                        // =0xffffffffffffffff
	add	x12, sp, #256
	mov	x13, sp
	mov	w14, #-2147483648               // =0x80000000
	mov	x15, x0
	mov	x16, x2
	b	.LBB0_3
.LBB0_2:                                //   in Loop: Header=BB0_3 Depth=1
	ldp	q0, q1, [sp]
	add	x18, x9, x17, lsl #2
	and	x17, x19, x7
	str	x17, [x10, x8, lsl #3]
	add	x8, x8, #1
	lsl	x17, x8, #6
	add	x16, x16, #256
	add	x15, x15, #256
	stp	q0, q1, [x18]
	ldp	q2, q0, [sp, #32]
	cmp	x17, x6
	add	x4, x4, #256
	stp	q2, q0, [x18, #32]
	ldp	q1, q0, [sp, #64]
	stp	q1, q0, [x18, #64]
	ldp	q2, q0, [sp, #96]
	stp	q2, q0, [x18, #96]
	ldp	q1, q0, [sp, #128]
	stp	q1, q0, [x18, #128]
	ldp	q2, q0, [sp, #160]
	stp	q2, q0, [x18, #160]
	ldp	q1, q0, [sp, #192]
	stp	q1, q0, [x18, #192]
	ldp	q2, q0, [sp, #224]
	stp	q2, q0, [x18, #224]
	b.ge	.LBB0_18
.LBB0_3:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_4 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_14 Depth 2
	sub	x23, x6, x17
	lsl	x21, x8, #3
	lsl	x25, x17, #2
	lsl	x22, x11, x23
	mov	x7, xzr
	mov	x18, xzr
	ldr	x19, [x1, x21]
	ldr	x20, [x3, x21]
	ldr	x21, [x5, x21]
	mvn	x24, x22
	add	x26, x0, x25
	add	x25, x2, x25
.LBB0_4:                                //   Parent Loop BB0_3 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x22, x7, #2
	ldrsw	x27, [x15, x22]
	ldrsw	x22, [x16, x22]
	smull	x22, w27, w22
	cmp	x22, w22, sxtw
	cset	w22, eq
	lsl	x22, x22, x7
	add	x7, x7, #1
	cmp	x7, #64
	orr	x18, x22, x18
	b.ne	.LBB0_4
// %bb.5:                               //   in Loop: Header=BB0_3 Depth=1
	ldp	q0, q3, [x25]
	cmp	x23, #63
	ldp	q1, q2, [x26]
	mov	x22, xzr
	ldp	q4, q6, [x25, #32]
	mov	x7, xzr
	ldp	q16, q17, [x26, #192]
	csinv	x23, x24, xzr, le
	mul	v0.4s, v0.4s, v1.4s
	ldp	q1, q5, [x26, #32]
	mul	v2.4s, v3.4s, v2.4s
	ldp	q3, q7, [x25, #64]
	ldp	q18, q19, [x25, #192]
	mul	v1.4s, v4.4s, v1.4s
	mul	v4.4s, v6.4s, v5.4s
	ldp	q5, q6, [x26, #64]
	stp	q0, q2, [sp, #256]
	mul	v0.4s, v3.4s, v5.4s
	mul	v2.4s, v7.4s, v6.4s
	stp	q1, q4, [sp, #288]
	ldp	q1, q3, [x26, #96]
	ldp	q4, q5, [x25, #96]
	stp	q0, q2, [sp, #320]
	ldp	q6, q0, [x26, #128]
	ldp	q7, q2, [x25, #128]
	mul	v1.4s, v4.4s, v1.4s
	mul	v3.4s, v5.4s, v3.4s
	mul	v4.4s, v7.4s, v6.4s
	mul	v0.4s, v2.4s, v0.4s
	ldp	q2, q5, [x26, #160]
	ldp	q6, q7, [x25, #160]
	stp	q1, q3, [sp, #352]
	mul	v1.4s, v18.4s, v16.4s
	stp	q4, q0, [sp, #384]
	ldp	q3, q0, [x25, #224]
	mul	v5.4s, v7.4s, v5.4s
	ldp	q4, q7, [x26, #224]
	mul	v2.4s, v6.4s, v2.4s
	mul	v6.4s, v19.4s, v17.4s
	mul	v3.4s, v3.4s, v4.4s
	mul	v0.4s, v0.4s, v7.4s
	stp	q2, q5, [sp, #416]
	stp	q1, q6, [sp, #448]
	stp	q3, q0, [sp, #480]
	b	.LBB0_7
.LBB0_6:                                //   in Loop: Header=BB0_7 Depth=2
	mov	x24, xzr
	lsl	x24, xzr, x22
	add	x22, x22, #1
	cmp	x22, #64
	orr	x7, x24, x7
	b.eq	.LBB0_11
.LBB0_7:                                //   Parent Loop BB0_3 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x25, x22, #2
	ldr	w24, [x4, x25]
	cbz	w24, .LBB0_6
// %bb.8:                               //   in Loop: Header=BB0_7 Depth=2
	ldr	w25, [x12, x25]
	cmp	w25, w14
	b.ne	.LBB0_10
// %bb.9:                               //   in Loop: Header=BB0_7 Depth=2
	cmn	w24, #1
	b.eq	.LBB0_6
.LBB0_10:                               //   in Loop: Header=BB0_7 Depth=2
	sdiv	w26, w25, w24
	msub	w24, w26, w24, w25
	cmp	w24, #0
	cset	w24, eq
	lsl	x24, x24, x22
	add	x22, x22, #1
	cmp	x22, #64
	orr	x7, x24, x7
	b.ne	.LBB0_7
.LBB0_11:                               //   in Loop: Header=BB0_3 Depth=1
	and	x19, x19, x23
	and	x20, x20, x21
	mov	x22, xzr
	and	x19, x19, x20
	and	x19, x19, x18
	b	.LBB0_14
.LBB0_12:                               //   in Loop: Header=BB0_14 Depth=2
	sdiv	w21, w20, w18
	msub	w18, w21, w18, w20
	cmp	w18, #0
	csel	w18, w21, wzr, eq
.LBB0_13:                               //   in Loop: Header=BB0_14 Depth=2
	str	w18, [x13, x22]
	add	x22, x22, #4
	cmp	x22, #256
	b.eq	.LBB0_2
.LBB0_14:                               //   Parent Loop BB0_3 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ldr	w18, [x4, x22]
	cbz	w18, .LBB0_13
// %bb.15:                              //   in Loop: Header=BB0_14 Depth=2
	ldr	w20, [x12, x22]
	cmp	w20, w14
	b.ne	.LBB0_12
// %bb.16:                              //   in Loop: Header=BB0_14 Depth=2
	cmn	w18, #1
	b.ne	.LBB0_12
// %bb.17:                              //   in Loop: Header=BB0_14 Depth=2
	mov	w18, wzr
	b	.LBB0_13
.LBB0_18:
	add	sp, sp, #512
	ldp	x20, x19, [sp, #64]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #48]             // 16-byte Folded Reload
	ldp	x24, x23, [sp, #32]             // 16-byte Folded Reload
	ldp	x26, x25, [sp, #16]             // 16-byte Folded Reload
	ldp	x29, x27, [sp], #80             // 16-byte Folded Reload
.LBB0_19:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
