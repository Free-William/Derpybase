	.text
	.file	"larger-count-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x4, #1
	b.lt	.LBB0_4
// %bb.1:
	str	d10, [sp, #-32]!                // 8-byte Folded Spill
	mov	x8, xzr
	add	x9, x2, #128
	add	x10, x0, #128
	add	x11, x7, #128
	mov	x12, #-1                        // =0xffffffffffffffff
	mov	x13, x4
	stp	d9, d8, [sp, #16]               // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q0, q1, [x10, #-128]
	lsl	x16, x12, x13
	ldp	q2, q3, [x9, #-128]
	cmp	x13, #63
	ldp	q4, q5, [x10, #-96]
	csinv	x16, x12, x16, gt
	ldp	q6, q7, [x9, #-96]
	add	x8, x8, #64
	smax	v0.4s, v0.4s, v2.4s
	smax	v1.4s, v1.4s, v3.4s
	cmp	x8, x4
	ldp	q17, q18, [x9, #-32]
	sub	x13, x13, #64
	smax	v3.4s, v4.4s, v6.4s
	smax	v4.4s, v5.4s, v7.4s
	ldp	q16, q5, [x10, #-64]
	ldp	q2, q6, [x9, #-64]
	ldp	q19, q20, [x10]
	ldp	q21, q22, [x9]
	smax	v2.4s, v16.4s, v2.4s
	ldp	q7, q16, [x10, #-32]
	ldp	q23, q24, [x10, #32]
	ldp	q25, q26, [x9, #32]
	ldp	q27, q28, [x10, #64]
	ldp	q29, q30, [x9, #64]
	ldp	q31, q8, [x10, #96]
	add	x10, x10, #256
	ldp	q9, q10, [x9, #96]
	stp	q0, q1, [x11, #-128]
	smax	v0.4s, v5.4s, v6.4s
	stp	q3, q4, [x11, #-96]
	smax	v1.4s, v7.4s, v17.4s
	smax	v3.4s, v16.4s, v18.4s
	smax	v4.4s, v19.4s, v21.4s
	add	x9, x9, #256
	ldr	x14, [x1], #8
	ldr	x15, [x3], #8
	stp	q2, q0, [x11, #-64]
	smax	v2.4s, v20.4s, v22.4s
	smax	v0.4s, v23.4s, v25.4s
	stp	q1, q3, [x11, #-32]
	smax	v1.4s, v24.4s, v26.4s
	smax	v3.4s, v27.4s, v29.4s
	and	x14, x14, x15
	and	x14, x14, x16
	stp	q4, q2, [x11]
	smax	v4.4s, v28.4s, v30.4s
	smax	v2.4s, v31.4s, v9.4s
	stp	q0, q1, [x11, #32]
	smax	v0.4s, v8.4s, v10.4s
	str	x14, [x6], #8
	stp	q3, q4, [x11, #64]
	stp	q2, q0, [x11, #96]
	add	x11, x11, #256
	b.lt	.LBB0_2
// %bb.3:
	ldp	d9, d8, [sp, #16]               // 16-byte Folded Reload
	ldr	d10, [sp], #32                  // 8-byte Folded Reload
.LBB0_4:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
