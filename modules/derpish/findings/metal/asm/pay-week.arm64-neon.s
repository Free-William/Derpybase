	.text
	.file	"pay-week-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x2, #1
	b.lt	.LBB0_4
// %bb.1:
	sub	sp, sp, #400
	mov	w9, #9363                       // =0x2493
	mvni	v27.4s, #7
	mov	x8, xzr
	movk	w9, #37449, lsl #16
	add	x10, x5, #128
	mov	x11, #-1                        // =0xffffffffffffffff
	dup	v2.4s, w9
	add	x9, x0, #128
	mov	x12, x2
	stp	d15, d14, [sp, #320]            // 16-byte Folded Spill
	stp	d13, d12, [sp, #336]            // 16-byte Folded Spill
	stp	d11, d10, [sp, #352]            // 16-byte Folded Spill
	stp	d9, d8, [sp, #368]              // 16-byte Folded Spill
	str	x29, [sp, #384]                 // 8-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	movi	v3.4s, #3
	ldp	q1, q0, [x9, #-128]
	movi	v17.4s, #3
	movi	v18.4s, #3
	lsl	x13, x11, x12
	ldr	x14, [x1], #8
	cmp	x12, #63
	str	q1, [sp, #192]                  // 16-byte Folded Spill
	csinv	x13, x11, x13, gt
	add	x8, x8, #64
	add	v8.4s, v1.4s, v3.4s
	add	v24.4s, v0.4s, v3.4s
	str	q0, [sp, #304]                  // 16-byte Folded Spill
	ldp	q1, q3, [x9, #-96]
	and	x13, x14, x13
	cmp	x8, x2
	sub	x12, x12, #64
	str	x13, [x4], #8
	smull2	v0.2d, v8.4s, v2.4s
	smull	v5.2d, v8.2s, v2.2s
	add	v30.4s, v1.4s, v17.4s
	stp	q1, q3, [sp, #272]              // 32-byte Folded Spill
	add	v29.4s, v3.4s, v17.4s
	smull2	v6.2d, v24.4s, v2.4s
	ldp	q3, q1, [x9, #-64]
	smull	v7.2d, v24.2s, v2.2s
	uzp2	v0.4s, v5.4s, v0.4s
	smull2	v5.2d, v30.4s, v2.4s
	smull	v19.2d, v30.2s, v2.2s
	stp	q3, q1, [sp, #240]              // 32-byte Folded Spill
	add	v4.4s, v3.4s, v17.4s
	add	v16.4s, v1.4s, v17.4s
	ldp	q1, q3, [x9, #-32]
	smull2	v20.2d, v29.4s, v2.4s
	smull	v23.2d, v29.2s, v2.2s
	uzp2	v6.4s, v7.4s, v6.4s
	uzp2	v5.4s, v19.4s, v5.4s
	add	v0.4s, v0.4s, v8.4s
	add	v25.4s, v1.4s, v17.4s
	smull2	v7.2d, v4.4s, v2.4s
	smull	v19.2d, v4.2s, v2.2s
	smull2	v28.2d, v16.4s, v2.4s
	smull	v31.2d, v16.2s, v2.2s
	add	v26.4s, v3.4s, v17.4s
	uzp2	v20.4s, v23.4s, v20.4s
	add	v6.4s, v6.4s, v24.4s
	stp	q16, q4, [sp, #64]              // 32-byte Folded Spill
	add	v5.4s, v5.4s, v30.4s
	sshr	v9.4s, v0.4s, #2
	stp	q3, q1, [sp, #208]              // 32-byte Folded Spill
	smull2	v10.2d, v25.4s, v2.4s
	smull	v11.2d, v25.2s, v2.2s
	uzp2	v7.4s, v19.4s, v7.4s
	uzp2	v28.4s, v31.4s, v28.4s
	ldp	q1, q3, [x9]
	add	v19.4s, v20.4s, v29.4s
	usra	v9.4s, v0.4s, #31
	sshr	v0.4s, v6.4s, #2
	uzp2	v31.4s, v11.4s, v10.4s
	sshr	v10.4s, v5.4s, #2
	smull2	v11.2d, v26.4s, v2.4s
	stp	q3, q1, [sp, #160]              // 32-byte Folded Spill
	add	v20.4s, v1.4s, v17.4s
	movi	v1.4s, #7
	sshr	v12.4s, v19.4s, #2
	add	v7.4s, v7.4s, v4.4s
	usra	v10.4s, v5.4s, #31
	smull	v5.2d, v26.2s, v2.2s
	usra	v0.4s, v6.4s, #31
	add	v6.4s, v28.4s, v16.4s
	add	v13.4s, v31.4s, v25.4s
	usra	v12.4s, v19.4s, #31
	ldp	q4, q17, [x9, #32]
	sshr	v15.4s, v7.4s, #2
	str	q20, [sp, #48]                  // 16-byte Folded Spill
	uzp2	v5.4s, v5.4s, v11.4s
	mls	v8.4s, v9.4s, v1.4s
	smull2	v11.2d, v20.4s, v2.4s
	sshr	v19.4s, v6.4s, #2
	add	v9.4s, v3.4s, v18.4s
	movi	v3.4s, #3
	usra	v15.4s, v7.4s, #31
	smull	v7.2d, v20.2s, v2.2s
	sshr	v21.4s, v13.4s, #2
	stp	q17, q4, [sp, #128]             // 32-byte Folded Spill
	usra	v19.4s, v6.4s, #31
	add	v6.4s, v5.4s, v26.4s
	mls	v30.4s, v10.4s, v1.4s
	mls	v24.4s, v0.4s, v1.4s
	add	v0.4s, v8.4s, v1.4s
	cmhi	v16.4s, v8.4s, v27.4s
	mls	v29.4s, v12.4s, v1.4s
	uzp2	v31.4s, v7.4s, v11.4s
	add	v11.4s, v17.4s, v3.4s
	ldp	q3, q28, [x9, #64]
	smull	v22.2d, v9.2s, v2.2s
	sshr	v5.4s, v6.4s, #2
	add	v23.4s, v30.4s, v1.4s
	cmhi	v7.4s, v30.4s, v27.4s
	bit	v8.16b, v0.16b, v16.16b
	smull2	v0.2d, v9.4s, v2.4s
	add	v10.4s, v4.4s, v18.4s
	usra	v21.4s, v13.4s, #31
	stp	q28, q3, [sp, #96]              // 32-byte Folded Spill
	add	v13.4s, v3.4s, v18.4s
	usra	v5.4s, v6.4s, #31
	cmhi	v6.4s, v29.4s, v27.4s
	add	v3.4s, v29.4s, v1.4s
	bsl	v7.16b, v23.16b, v30.16b
	add	v12.4s, v24.4s, v1.4s
	smull2	v18.2d, v11.4s, v2.4s
	uzp2	v23.4s, v22.4s, v0.4s
	smull2	v4.2d, v10.4s, v2.4s
	smull	v17.2d, v10.2s, v2.2s
	mov	v0.16b, v6.16b
	smull	v14.2d, v11.2s, v2.2s
	cmhi	v16.4s, v24.4s, v27.4s
	add	v6.4s, v31.4s, v20.4s
	str	q7, [sp]                        // 16-byte Folded Spill
	smull	v7.2d, v13.2s, v2.2s
	bsl	v0.16b, v3.16b, v29.16b
	uzp2	v4.4s, v17.4s, v4.4s
	smull2	v17.2d, v13.4s, v2.4s
	bif	v12.16b, v24.16b, v16.16b
	ldp	q16, q22, [sp, #64]             // 32-byte Folded Reload
	uzp2	v3.4s, v14.4s, v18.4s
	add	v18.4s, v23.4s, v9.4s
	sshr	v23.4s, v6.4s, #2
	mls	v25.4s, v21.4s, v1.4s
	mls	v26.4s, v5.4s, v1.4s
	str	q0, [sp, #32]                   // 16-byte Folded Spill
	ldr	q0, [sp, #192]                  // 16-byte Folded Reload
	uzp2	v17.4s, v7.4s, v17.4s
	movi	v7.4s, #3
	add	v4.4s, v4.4s, v10.4s
	mls	v22.4s, v15.4s, v1.4s
	sub	v0.4s, v0.4s, v8.4s
	add	v3.4s, v3.4s, v11.4s
	mls	v16.4s, v19.4s, v1.4s
	usra	v23.4s, v6.4s, #31
	add	v6.4s, v17.4s, v13.4s
	sshr	v17.4s, v4.4s, #2
	mov	v21.16b, v22.16b
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	movi	v0.4s, #3
	sshr	v31.4s, v3.4s, #2
	mov	v19.16b, v16.16b
	usra	v17.4s, v4.4s, #31
	usra	v31.4s, v3.4s, #31
	add	v24.4s, v28.4s, v0.4s
	ldp	q0, q29, [x9, #96]
	add	x9, x9, #256
	add	v30.4s, v29.4s, v7.4s
	add	v15.4s, v0.4s, v7.4s
	sshr	v7.4s, v18.4s, #2
	smull2	v20.2d, v24.4s, v2.4s
	smull	v28.2d, v24.2s, v2.2s
	str	q0, [sp, #192]                  // 16-byte Folded Spill
	usra	v7.4s, v18.4s, #31
	mls	v10.4s, v17.4s, v1.4s
	smull2	v18.2d, v30.4s, v2.4s
	smull	v0.2d, v30.2s, v2.2s
	smull2	v8.2d, v15.4s, v2.4s
	smull	v14.2d, v15.2s, v2.2s
	uzp2	v4.4s, v28.4s, v20.4s
	add	v20.4s, v22.4s, v1.4s
	sshr	v28.4s, v6.4s, #2
	mls	v11.4s, v31.4s, v1.4s
	ldr	q31, [sp, #256]                 // 16-byte Folded Reload
	uzp2	v5.4s, v0.4s, v18.4s
	cmhi	v18.4s, v22.4s, v27.4s
	add	v0.4s, v25.4s, v1.4s
	uzp2	v3.4s, v14.4s, v8.4s
	add	v8.4s, v16.4s, v1.4s
	cmhi	v14.4s, v16.4s, v27.4s
	usra	v28.4s, v6.4s, #31
	cmhi	v6.4s, v25.4s, v27.4s
	add	v22.4s, v26.4s, v1.4s
	bsl	v18.16b, v20.16b, v21.16b
	ldr	q20, [sp, #304]                 // 16-byte Folded Reload
	add	v4.4s, v4.4s, v24.4s
	mls	v9.4s, v7.4s, v1.4s
	sub	v16.4s, v20.4s, v12.4s
	cmhi	v20.4s, v26.4s, v27.4s
	bif	v8.16b, v19.16b, v14.16b
	mov	v19.16b, v6.16b
	add	v3.4s, v3.4s, v15.4s
	sshr	v21.4s, v4.4s, #2
	bsl	v20.16b, v22.16b, v26.16b
	cmhi	v17.4s, v9.4s, v27.4s
	cmhi	v26.4s, v11.4s, v27.4s
	bsl	v19.16b, v0.16b, v25.16b
	ldp	q25, q22, [sp, #272]            // 32-byte Folded Reload
	add	v0.4s, v5.4s, v30.4s
	ldp	q7, q5, [sp]                    // 32-byte Folded Reload
	mls	v13.4s, v28.4s, v1.4s
	usra	v21.4s, v4.4s, #31
	sshr	v4.4s, v3.4s, #2
	sub	v31.4s, v31.4s, v8.4s
	sub	v6.4s, v25.4s, v7.4s
	cmhi	v25.4s, v10.4s, v27.4s
	stp	q5, q16, [x10, #-128]
	ldp	q5, q16, [sp, #32]              // 32-byte Folded Reload
	usra	v4.4s, v3.4s, #31
	mov	v7.16b, v25.16b
	add	v28.4s, v13.4s, v1.4s
	sub	v12.4s, v22.4s, v5.4s
	sshr	v5.4s, v0.4s, #2
	mls	v16.4s, v23.4s, v1.4s
	ldr	q22, [sp, #240]                 // 16-byte Folded Reload
	add	v23.4s, v11.4s, v1.4s
	mls	v24.4s, v21.4s, v1.4s
	cmhi	v21.4s, v13.4s, v27.4s
	usra	v5.4s, v0.4s, #31
	sub	v18.4s, v22.4s, v18.4s
	add	v22.4s, v10.4s, v1.4s
	add	v0.4s, v16.4s, v1.4s
	stp	q6, q12, [x10, #-96]
	cmhi	v3.4s, v16.4s, v27.4s
	mov	v14.16b, v16.16b
	add	v16.4s, v9.4s, v1.4s
	mls	v15.4s, v4.4s, v1.4s
	add	v4.4s, v24.4s, v1.4s
	cmhi	v6.4s, v24.4s, v27.4s
	stp	q18, q31, [x10, #-64]
	bsl	v7.16b, v22.16b, v10.16b
	mov	v22.16b, v21.16b
	bif	v0.16b, v14.16b, v3.16b
	mov	v3.16b, v17.16b
	add	v18.4s, v15.4s, v1.4s
	bif	v4.16b, v24.16b, v6.16b
	cmhi	v6.4s, v15.4s, v27.4s
	mls	v30.4s, v5.4s, v1.4s
	ldp	q17, q5, [sp, #208]             // 32-byte Folded Reload
	bsl	v3.16b, v16.16b, v9.16b
	mov	v16.16b, v26.16b
	bsl	v22.16b, v28.16b, v13.16b
	sub	v17.4s, v17.4s, v20.4s
	sub	v5.4s, v5.4s, v19.4s
	bsl	v6.16b, v18.16b, v15.16b
	add	v20.4s, v30.4s, v1.4s
	ldr	q1, [sp, #176]                  // 16-byte Folded Reload
	bsl	v16.16b, v23.16b, v11.16b
	cmhi	v21.4s, v30.4s, v27.4s
	sub	v0.4s, v1.4s, v0.4s
	ldr	q1, [sp, #160]                  // 16-byte Folded Reload
	stp	q5, q17, [x10, #-32]
	sub	v3.4s, v1.4s, v3.4s
	ldp	q1, q5, [sp, #128]              // 32-byte Folded Reload
	sub	v7.4s, v5.4s, v7.4s
	sub	v5.4s, v1.4s, v16.4s
	mov	v16.16b, v21.16b
	stp	q0, q3, [x10]
	ldp	q0, q1, [sp, #96]               // 32-byte Folded Reload
	ldr	q3, [sp, #192]                  // 16-byte Folded Reload
	sub	v1.4s, v1.4s, v22.4s
	bsl	v16.16b, v20.16b, v30.16b
	sub	v0.4s, v0.4s, v4.4s
	sub	v3.4s, v3.4s, v6.4s
	stp	q7, q5, [x10, #32]
	sub	v4.4s, v29.4s, v16.4s
	stp	q1, q0, [x10, #64]
	stp	q3, q4, [x10, #96]
	add	x10, x10, #256
	b.lt	.LBB0_2
// %bb.3:
	ldp	d9, d8, [sp, #368]              // 16-byte Folded Reload
	ldr	x29, [sp, #384]                 // 8-byte Folded Reload
	ldp	d11, d10, [sp, #352]            // 16-byte Folded Reload
	ldp	d13, d12, [sp, #336]            // 16-byte Folded Reload
	ldp	d15, d14, [sp, #320]            // 16-byte Folded Reload
	add	sp, sp, #400
.LBB0_4:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
