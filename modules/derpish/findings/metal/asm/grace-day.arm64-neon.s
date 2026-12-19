	.text
	.file	"grace-day-k.c"
	.section	.rodata.cst16,"aM",@progbits,16
	.p2align	4, 0x0                          // -- Begin function derpish
.LCPI0_0:
	.xword	1152921504606846976             // 0x1000000000000000
	.xword	2305843009213693952             // 0x2000000000000000
.LCPI0_1:
	.xword	4611686018427387904             // 0x4000000000000000
	.xword	-9223372036854775808            // 0x8000000000000000
.LCPI0_2:
	.xword	288230376151711744              // 0x400000000000000
	.xword	576460752303423488              // 0x800000000000000
.LCPI0_3:
	.xword	72057594037927936               // 0x100000000000000
	.xword	144115188075855872              // 0x200000000000000
.LCPI0_4:
	.xword	4503599627370496                // 0x10000000000000
	.xword	9007199254740992                // 0x20000000000000
.LCPI0_5:
	.xword	18014398509481984               // 0x40000000000000
	.xword	36028797018963968               // 0x80000000000000
.LCPI0_6:
	.xword	1125899906842624                // 0x4000000000000
	.xword	2251799813685248                // 0x8000000000000
.LCPI0_7:
	.xword	281474976710656                 // 0x1000000000000
	.xword	562949953421312                 // 0x2000000000000
.LCPI0_8:
	.xword	17592186044416                  // 0x100000000000
	.xword	35184372088832                  // 0x200000000000
.LCPI0_9:
	.xword	70368744177664                  // 0x400000000000
	.xword	140737488355328                 // 0x800000000000
.LCPI0_10:
	.xword	4398046511104                   // 0x40000000000
	.xword	8796093022208                   // 0x80000000000
.LCPI0_11:
	.xword	1099511627776                   // 0x10000000000
	.xword	2199023255552                   // 0x20000000000
.LCPI0_12:
	.xword	68719476736                     // 0x1000000000
	.xword	137438953472                    // 0x2000000000
.LCPI0_13:
	.xword	274877906944                    // 0x4000000000
	.xword	549755813888                    // 0x8000000000
.LCPI0_14:
	.xword	17179869184                     // 0x400000000
	.xword	34359738368                     // 0x800000000
.LCPI0_15:
	.xword	4294967296                      // 0x100000000
	.xword	8589934592                      // 0x200000000
.LCPI0_16:
	.xword	268435456                       // 0x10000000
	.xword	536870912                       // 0x20000000
.LCPI0_17:
	.xword	1073741824                      // 0x40000000
	.xword	2147483648                      // 0x80000000
.LCPI0_18:
	.xword	67108864                        // 0x4000000
	.xword	134217728                       // 0x8000000
.LCPI0_19:
	.xword	16777216                        // 0x1000000
	.xword	33554432                        // 0x2000000
.LCPI0_20:
	.xword	1048576                         // 0x100000
	.xword	2097152                         // 0x200000
.LCPI0_21:
	.xword	4194304                         // 0x400000
	.xword	8388608                         // 0x800000
.LCPI0_22:
	.xword	262144                          // 0x40000
	.xword	524288                          // 0x80000
.LCPI0_23:
	.xword	65536                           // 0x10000
	.xword	131072                          // 0x20000
.LCPI0_24:
	.xword	4096                            // 0x1000
	.xword	8192                            // 0x2000
.LCPI0_25:
	.xword	16384                           // 0x4000
	.xword	32768                           // 0x8000
.LCPI0_26:
	.xword	1024                            // 0x400
	.xword	2048                            // 0x800
.LCPI0_27:
	.xword	256                             // 0x100
	.xword	512                             // 0x200
.LCPI0_28:
	.xword	16                              // 0x10
	.xword	32                              // 0x20
.LCPI0_29:
	.xword	64                              // 0x40
	.xword	128                             // 0x80
.LCPI0_30:
	.xword	1                               // 0x1
	.xword	2                               // 0x2
.LCPI0_31:
	.xword	4                               // 0x4
	.xword	8                               // 0x8
	.text
	.globl	derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x4, #1
	b.lt	.LBB0_4
// %bb.1:
	stp	d15, d14, [sp, #-80]!           // 16-byte Folded Spill
	stp	d13, d12, [sp, #16]             // 16-byte Folded Spill
	stp	d11, d10, [sp, #32]             // 16-byte Folded Spill
	stp	d9, d8, [sp, #48]               // 16-byte Folded Spill
	str	x29, [sp, #64]                  // 8-byte Folded Spill
	sub	sp, sp, #832
	adrp	x12, .LCPI0_0
	adrp	x13, .LCPI0_1
	adrp	x14, .LCPI0_31
	ldr	q0, [x12, :lo12:.LCPI0_0]
	adrp	x12, .LCPI0_2
	mov	x8, xzr
	add	x9, x2, #128
	add	x10, x0, #128
	add	x11, x7, #128
	str	q0, [sp, #192]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_1]
	adrp	x13, .LCPI0_4
	str	q0, [sp, #176]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_2]
	adrp	x12, .LCPI0_3
	str	q0, [sp, #160]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_3]
	adrp	x12, .LCPI0_5
	str	q0, [sp, #144]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_4]
	adrp	x13, .LCPI0_7
	str	q0, [sp, #768]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_5]
	adrp	x12, .LCPI0_6
	str	q0, [sp, #752]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_6]
	adrp	x12, .LCPI0_8
	str	q0, [sp, #736]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_7]
	adrp	x13, .LCPI0_10
	str	q0, [sp, #128]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_8]
	adrp	x12, .LCPI0_9
	str	q0, [sp, #720]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_9]
	adrp	x12, .LCPI0_11
	str	q0, [sp, #704]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_10]
	adrp	x13, .LCPI0_13
	str	q0, [sp, #688]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_11]
	adrp	x12, .LCPI0_12
	str	q0, [sp, #672]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_12]
	adrp	x12, .LCPI0_14
	str	q0, [sp, #656]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_13]
	adrp	x13, .LCPI0_16
	str	q0, [sp, #640]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_14]
	adrp	x12, .LCPI0_15
	str	q0, [sp, #624]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_15]
	adrp	x12, .LCPI0_17
	str	q0, [sp, #608]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_16]
	adrp	x13, .LCPI0_19
	str	q0, [sp, #112]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_17]
	adrp	x12, .LCPI0_18
	str	q0, [sp, #592]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_18]
	adrp	x12, .LCPI0_20
	str	q0, [sp, #576]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_19]
	adrp	x13, .LCPI0_22
	str	q0, [sp, #560]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_20]
	adrp	x12, .LCPI0_21
	str	q0, [sp, #544]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_21]
	adrp	x12, .LCPI0_23
	str	q0, [sp, #528]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_22]
	adrp	x13, .LCPI0_25
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_23]
	adrp	x12, .LCPI0_24
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_24]
	adrp	x12, .LCPI0_26
	str	q0, [sp, #96]                   // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_25]
	adrp	x13, .LCPI0_28
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_26]
	adrp	x12, .LCPI0_27
	str	q0, [sp, #80]                   // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_27]
	adrp	x12, .LCPI0_29
	str	q0, [sp, #64]                   // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_28]
	adrp	x13, .LCPI0_30
	str	q0, [sp, #48]                   // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_29]
	mov	x12, #-1                        // =0xffffffffffffffff
	str	q0, [sp, #32]                   // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_30]
	mov	w13, #1734                      // =0x6c6
	movk	w13, #65525, lsl #16
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	ldr	q0, [x14, :lo12:.LCPI0_31]
	mov	x14, x4
	str	q0, [sp]                        // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q6, q5, [x9, #96]
	lsl	x16, x12, x14
	ldp	q4, q3, [x10, #96]
	cmp	x14, #63
	ldp	q18, q16, [x9, #64]
	csinv	x16, x12, x16, gt
	ldp	q26, q25, [x10, #64]
	add	x8, x8, #64
	smax	v7.4s, v4.4s, v6.4s
	ldp	q19, q17, [x9, #-32]
	ldp	q22, q21, [x9, #-64]
	smax	v5.4s, v3.4s, v5.4s
	smax	v0.4s, v25.4s, v16.4s
	ldp	q16, q6, [x10, #-32]
	ldp	q28, q24, [x9, #-96]
	cmp	x8, x4
	ldp	q10, q9, [x10, #32]
	smin	v4.4s, v4.4s, v7.4s
	smax	v20.4s, v6.4s, v17.4s
	ldp	q23, q17, [x10, #-64]
	smax	v30.4s, v16.4s, v19.4s
	ldp	q19, q29, [x10, #-96]
	ldp	q13, q12, [x10]
	smin	v5.4s, v3.4s, v5.4s
	smax	v31.4s, v17.4s, v21.4s
	ldp	q1, q15, [x9]
	smax	v21.4s, v29.4s, v24.4s
	ldp	q11, q24, [x9, #32]
	smax	v8.4s, v23.4s, v22.4s
	smax	v22.4s, v19.4s, v28.4s
	smax	v28.4s, v26.4s, v18.4s
	smax	v18.4s, v12.4s, v15.4s
	smin	v6.4s, v6.4s, v20.4s
	smax	v1.4s, v13.4s, v1.4s
	smax	v2.4s, v9.4s, v24.4s
	movi	v3.4s, #128, lsl #24
	smax	v11.4s, v10.4s, v11.4s
	stp	q4, q5, [sp, #448]              // 32-byte Folded Spill
	smin	v25.4s, v25.4s, v0.4s
	ldr	q24, [sp, #96]                  // 16-byte Folded Reload
	smin	v14.4s, v19.4s, v22.4s
	smin	v19.4s, v17.4s, v31.4s
	smin	v17.4s, v16.4s, v30.4s
	ldp	q20, q16, [x10, #-128]
	smin	v22.4s, v29.4s, v21.4s
	smin	v21.4s, v23.4s, v8.4s
	str	q6, [sp, #784]                  // 16-byte Folded Spill
	smin	v7.4s, v12.4s, v18.4s
	smin	v6.4s, v9.4s, v2.4s
	smin	v27.4s, v13.4s, v1.4s
	smin	v31.4s, v10.4s, v11.4s
	cmeq	v1.4s, v16.4s, v3.4s
	cmeq	v2.4s, v20.4s, v3.4s
	smin	v26.4s, v26.4s, v28.4s
	cmeq	v30.4s, v22.4s, v3.4s
	mov	v23.16b, v22.16b
	stp	q7, q22, [sp, #352]             // 32-byte Folded Spill
	stp	q19, q21, [sp, #800]            // 32-byte Folded Spill
	cmeq	v29.4s, v21.4s, v3.4s
	cmeq	v8.4s, v14.4s, v3.4s
	ushll	v9.2d, v1.2s, #0
	ushll	v10.2d, v2.2s, #0
	ushll	v13.2d, v30.2s, #0
	ushll2	v30.2d, v30.4s, #0
	stp	q20, q6, [sp, #416]             // 32-byte Folded Spill
	cmeq	v28.4s, v6.4s, v3.4s
	cmeq	v11.4s, v7.4s, v3.4s
	ushll2	v1.2d, v1.4s, #0
	ldp	q7, q22, [sp, #32]              // 32-byte Folded Reload
	ushll2	v2.2d, v2.4s, #0
	ldp	q6, q21, [sp]                   // 32-byte Folded Reload
	ushll	v12.2d, v29.2s, #0
	ushll	v15.2d, v8.2s, #0
	str	q17, [sp, #224]                 // 16-byte Folded Spill
	cmeq	v0.4s, v4.4s, v3.4s
	bic	v9.16b, v22.16b, v9.16b
	stp	q14, q16, [sp, #384]            // 32-byte Folded Spill
	mov	v18.16b, v14.16b
	bic	v10.16b, v21.16b, v10.16b
	cmeq	v14.4s, v17.4s, v3.4s
	ldr	q4, [sp, #496]                  // 16-byte Folded Reload
	ldr	q17, [sp, #64]                  // 16-byte Folded Reload
	bic	v1.16b, v7.16b, v1.16b
	bic	v2.16b, v6.16b, v2.16b
	ushll2	v29.2d, v29.4s, #0
	bic	v12.16b, v4.16b, v12.16b
	bic	v13.16b, v24.16b, v13.16b
	bic	v15.16b, v17.16b, v15.16b
	orr	v9.16b, v9.16b, v10.16b
	ldr	q4, [sp, #512]                  // 16-byte Folded Reload
	stp	q31, q27, [sp, #256]            // 32-byte Folded Spill
	orr	v1.16b, v1.16b, v2.16b
	sshll	v2.2d, v11.2s, #0
	str	q0, [sp, #208]                  // 16-byte Folded Spill
	sshll2	v0.2d, v11.4s, #0
	cmeq	v11.4s, v27.4s, v3.4s
	bic	v27.16b, v4.16b, v29.16b
	ldr	q4, [sp, #480]                  // 16-byte Folded Reload
	orr	v9.16b, v15.16b, v9.16b
	orr	v12.16b, v12.16b, v13.16b
	cmeq	v10.4s, v19.4s, v3.4s
	ushll	v13.2d, v14.2s, #0
	bic	v30.16b, v4.16b, v30.16b
	ldr	q4, [sp, #784]                  // 16-byte Folded Reload
	ushll2	v8.2d, v8.4s, #0
	ushll2	v14.2d, v14.4s, #0
	ldr	q19, [sp, #80]                  // 16-byte Folded Reload
	stp	q26, q25, [sp, #288]            // 32-byte Folded Spill
	orr	v29.16b, v12.16b, v9.16b
	cmeq	v9.4s, v4.4s, v3.4s
	ldr	q4, [sp, #560]                  // 16-byte Folded Reload
	ushll	v15.2d, v10.2s, #0
	ushll2	v10.2d, v10.4s, #0
	bic	v8.16b, v19.16b, v8.16b
	bic	v12.16b, v4.16b, v13.16b
	ldr	q4, [sp, #544]                  // 16-byte Folded Reload
	orr	v27.16b, v27.16b, v30.16b
	cmeq	v30.4s, v31.4s, v3.4s
	cmeq	v5.4s, v5.4s, v3.4s
	add	x9, x9, #256
	bic	v13.16b, v4.16b, v15.16b
	ldr	q4, [sp, #576]                  // 16-byte Folded Reload
	orr	v1.16b, v8.16b, v1.16b
	sshll2	v8.2d, v11.4s, #0
	sshll	v11.2d, v11.2s, #0
	add	x10, x10, #256
	bic	v14.16b, v4.16b, v14.16b
	ldr	q4, [sp, #528]                  // 16-byte Folded Reload
	str	q5, [sp, #240]                  // 16-byte Folded Spill
	orr	v12.16b, v12.16b, v13.16b
	ushll2	v13.2d, v9.4s, #0
	ushll	v9.2d, v9.2s, #0
	bic	v10.16b, v4.16b, v10.16b
	ldr	q4, [sp, #640]                  // 16-byte Folded Reload
	orr	v1.16b, v27.16b, v1.16b
	cmeq	v27.4s, v26.4s, v3.4s
	ldr	x17, [x1], #8
	bic	v0.16b, v4.16b, v0.16b
	ldr	q4, [sp, #624]                  // 16-byte Folded Reload
	sub	x14, x14, #64
	orr	v10.16b, v14.16b, v10.16b
	sshll	v14.2d, v30.2s, #0
	sshll2	v30.2d, v30.4s, #0
	bic	v8.16b, v4.16b, v8.16b
	ldr	q4, [sp, #656]                  // 16-byte Folded Reload
	ldr	x18, [x3], #8
	bic	v2.16b, v4.16b, v2.16b
	ldr	q4, [sp, #608]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v8.16b
	cmeq	v8.4s, v25.4s, v3.4s
	ldr	q25, [sp, #112]                 // 16-byte Folded Reload
	bic	v11.16b, v4.16b, v11.16b
	ldr	q4, [sp, #592]                  // 16-byte Folded Reload
	and	x17, x17, x18
	bic	v9.16b, v25.16b, v9.16b
	and	x16, x17, x16
	bic	v13.16b, v4.16b, v13.16b
	ldp	q4, q3, [sp, #672]              // 32-byte Folded Reload
	orr	v2.16b, v2.16b, v11.16b
	sshll2	v11.2d, v28.4s, #0
	sshll	v28.2d, v28.2s, #0
	bic	v30.16b, v3.16b, v30.16b
	orr	v9.16b, v9.16b, v12.16b
	orr	v10.16b, v13.16b, v10.16b
	sshll2	v13.2d, v8.4s, #0
	sshll2	v12.2d, v27.4s, #0
	bic	v14.16b, v4.16b, v14.16b
	ldp	q3, q4, [sp, #704]              // 32-byte Folded Reload
	orr	v0.16b, v30.16b, v0.16b
	dup	v30.4s, w13
	orr	v29.16b, v9.16b, v29.16b
	orr	v1.16b, v10.16b, v1.16b
	sshll	v8.2d, v8.2s, #0
	sshll	v27.2d, v27.2s, #0
	bic	v28.16b, v4.16b, v28.16b
	bic	v11.16b, v3.16b, v11.16b
	orr	v2.16b, v14.16b, v2.16b
	ldp	q3, q4, [sp, #736]              // 32-byte Folded Reload
	cmgt	v10.4s, v20.4s, v30.4s
	orr	v0.16b, v11.16b, v0.16b
	orr	v2.16b, v28.16b, v2.16b
	cmgt	v11.4s, v16.4s, v30.4s
	bic	v13.16b, v4.16b, v13.16b
	bic	v9.16b, v3.16b, v12.16b
	ldr	q3, [sp, #768]                  // 16-byte Folded Reload
	ldr	q28, [sp, #128]                 // 16-byte Folded Reload
	sshll2	v12.2d, v5.4s, #0
	ldr	q5, [sp, #496]                  // 16-byte Folded Reload
	orr	v4.16b, v0.16b, v1.16b
	orr	v0.16b, v2.16b, v29.16b
	bic	v8.16b, v3.16b, v8.16b
	bic	v27.16b, v28.16b, v27.16b
	ldr	q3, [sp, #208]                  // 16-byte Folded Reload
	ushll2	v1.2d, v10.4s, #0
	ushll2	v2.2d, v11.4s, #0
	ldp	q16, q29, [sp, #144]            // 32-byte Folded Reload
	stp	q0, q4, [sp, #320]              // 32-byte Folded Spill
	ldr	q0, [sp, #816]                  // 16-byte Folded Reload
	orr	v4.16b, v13.16b, v9.16b
	sshll	v31.2d, v3.2s, #0
	sshll2	v14.2d, v3.4s, #0
	orr	v27.16b, v8.16b, v27.16b
	cmgt	v13.4s, v0.4s, v30.4s
	ushll	v8.2d, v10.2s, #0
	ushll	v9.2d, v11.2s, #0
	cmgt	v10.4s, v18.4s, v30.4s
	and	v1.16b, v1.16b, v6.16b
	and	v2.16b, v2.16b, v7.16b
	cmgt	v11.4s, v23.4s, v30.4s
	bic	v31.16b, v16.16b, v31.16b
	bic	v14.16b, v29.16b, v14.16b
	ushll	v3.2d, v13.2s, #0
	and	v8.16b, v8.16b, v21.16b
	and	v9.16b, v9.16b, v22.16b
	ushll	v15.2d, v10.2s, #0
	orr	v1.16b, v2.16b, v1.16b
	ushll2	v2.2d, v10.4s, #0
	ldr	q22, [sp, #176]                 // 16-byte Folded Reload
	ushll	v0.2d, v11.2s, #0
	orr	v4.16b, v14.16b, v4.16b
	and	v3.16b, v3.16b, v5.16b
	orr	v5.16b, v31.16b, v27.16b
	orr	v9.16b, v9.16b, v8.16b
	bic	v8.16b, v22.16b, v12.16b
	and	v10.16b, v15.16b, v17.16b
	and	v2.16b, v2.16b, v19.16b
	and	v0.16b, v0.16b, v24.16b
	ushll2	v11.2d, v11.4s, #0
	ushll2	v12.2d, v13.4s, #0
	str	q5, [sp, #208]                  // 16-byte Folded Spill
	ldp	q24, q5, [sp, #784]             // 32-byte Folded Reload
	orr	v8.16b, v8.16b, v4.16b
	orr	v4.16b, v10.16b, v9.16b
	orr	v10.16b, v2.16b, v1.16b
	ldr	q1, [sp, #480]                  // 16-byte Folded Reload
	ldr	q2, [sp, #512]                  // 16-byte Folded Reload
	ldr	q31, [sp, #224]                 // 16-byte Folded Reload
	cmgt	v27.4s, v5.4s, v30.4s
	orr	v0.16b, v3.16b, v0.16b
	ldr	q23, [sp, #352]                 // 16-byte Folded Reload
	and	v1.16b, v11.16b, v1.16b
	and	v2.16b, v12.16b, v2.16b
	cmgt	v13.4s, v31.4s, v30.4s
	ldp	q21, q26, [sp, #256]            // 32-byte Folded Reload
	cmgt	v12.4s, v23.4s, v30.4s
	ushll2	v3.2d, v27.4s, #0
	ushll	v27.2d, v27.2s, #0
	orr	v9.16b, v0.16b, v4.16b
	orr	v5.16b, v2.16b, v1.16b
	ldp	q1, q6, [sp, #528]              // 32-byte Folded Reload
	ushll2	v0.2d, v13.4s, #0
	cmgt	v4.4s, v24.4s, v30.4s
	ushll	v11.2d, v13.2s, #0
	cmgt	v2.4s, v26.4s, v30.4s
	sshll	v15.2d, v12.2s, #0
	ldr	q17, [sp, #464]                 // 16-byte Folded Reload
	and	v27.16b, v27.16b, v6.16b
	and	v3.16b, v3.16b, v1.16b
	ldp	q6, q1, [sp, #560]              // 32-byte Folded Reload
	ushll2	v13.2d, v4.4s, #0
	ushll	v4.2d, v4.2s, #0
	sshll	v14.2d, v2.2s, #0
	sshll2	v2.2d, v2.4s, #0
	ldp	q19, q18, [sp, #432]            // 32-byte Folded Reload
	and	v0.16b, v0.16b, v1.16b
	and	v11.16b, v11.16b, v6.16b
	cmgt	v1.4s, v21.4s, v30.4s
	orr	v0.16b, v0.16b, v3.16b
	and	v3.16b, v4.16b, v25.16b
	orr	v27.16b, v11.16b, v27.16b
	ldp	q4, q6, [sp, #592]              // 32-byte Folded Reload
	sshll2	v11.2d, v12.4s, #0
	ldp	q20, q25, [sp, #288]            // 32-byte Folded Reload
	orr	v3.16b, v3.16b, v27.16b
	and	v12.16b, v14.16b, v6.16b
	ldr	q6, [sp, #656]                  // 16-byte Folded Reload
	and	v4.16b, v13.16b, v4.16b
	sshll	v14.2d, v1.2s, #0
	sshll2	v1.2d, v1.4s, #0
	and	v13.16b, v15.16b, v6.16b
	ldp	q7, q6, [sp, #624]              // 32-byte Folded Reload
	cmgt	v15.4s, v20.4s, v30.4s
	orr	v3.16b, v3.16b, v9.16b
	and	v2.16b, v2.16b, v7.16b
	orr	v7.16b, v5.16b, v10.16b
	orr	v5.16b, v4.16b, v0.16b
	ldr	q0, [sp, #672]                  // 16-byte Folded Reload
	and	v11.16b, v11.16b, v6.16b
	cmgt	v4.4s, v25.4s, v30.4s
	orr	v27.16b, v13.16b, v12.16b
	sshll	v12.2d, v15.2s, #0
	and	v10.16b, v14.16b, v0.16b
	ldr	q0, [sp, #240]                  // 16-byte Folded Reload
	cmgt	v14.4s, v18.4s, v30.4s
	orr	v2.16b, v11.16b, v2.16b
	sshll2	v11.2d, v15.4s, #0
	sshll2	v13.2d, v4.4s, #0
	sshll	v6.2d, v0.2s, #0
	ldr	q0, [sp, #688]                  // 16-byte Folded Reload
	sshll	v4.2d, v4.2s, #0
	orr	v27.16b, v10.16b, v27.16b
	cmgt	v10.4s, v19.4s, v30.4s
	and	v12.16b, v12.16b, v28.16b
	and	v1.16b, v1.16b, v0.16b
	ldr	q0, [sp, #736]                  // 16-byte Folded Reload
	cmgt	v30.4s, v17.4s, v30.4s
	ldr	q28, [sp, #704]                 // 16-byte Folded Reload
	orr	v5.16b, v5.16b, v7.16b
	and	v11.16b, v11.16b, v0.16b
	ldp	q0, q7, [sp, #752]              // 32-byte Folded Reload
	sshll2	v15.2d, v10.4s, #0
	orr	v1.16b, v1.16b, v2.16b
	sshll	v2.2d, v10.2s, #0
	sshll	v10.2d, v14.2s, #0
	and	v4.16b, v4.16b, v7.16b
	and	v13.16b, v13.16b, v0.16b
	sshll2	v0.2d, v14.4s, #0
	ldr	q14, [sp, #192]                 // 16-byte Folded Reload
	orr	v4.16b, v4.16b, v12.16b
	and	v12.16b, v15.16b, v28.16b
	ldr	q28, [sp, #720]                 // 16-byte Folded Reload
	bic	v6.16b, v14.16b, v6.16b
	and	v10.16b, v10.16b, v16.16b
	ldr	q16, [sp, #208]                 // 16-byte Folded Reload
	orr	v11.16b, v13.16b, v11.16b
	sshll2	v13.2d, v30.4s, #0
	and	v0.16b, v0.16b, v29.16b
	and	v2.16b, v2.16b, v28.16b
	sshll	v30.2d, v30.2s, #0
	orr	v1.16b, v12.16b, v1.16b
	orr	v6.16b, v6.16b, v16.16b
	orr	v4.16b, v10.16b, v4.16b
	and	v7.16b, v13.16b, v22.16b
	ldp	q16, q22, [sp, #320]            // 32-byte Folded Reload
	orr	v0.16b, v0.16b, v11.16b
	orr	v2.16b, v2.16b, v27.16b
	and	v27.16b, v30.16b, v14.16b
	orr	v1.16b, v1.16b, v5.16b
	ldr	q5, [sp, #416]                  // 16-byte Folded Reload
	orr	v6.16b, v6.16b, v16.16b
	movi	v16.2d, #0xffffffffffffffff
	orr	v28.16b, v8.16b, v22.16b
	orr	v0.16b, v7.16b, v0.16b
	orr	v2.16b, v2.16b, v3.16b
	orr	v3.16b, v27.16b, v4.16b
	ldp	q7, q4, [sp, #384]              // 32-byte Folded Reload
	orr	v6.16b, v6.16b, v28.16b
	add	v5.4s, v5.4s, v16.4s
	orr	v2.16b, v3.16b, v2.16b
	orr	v0.16b, v0.16b, v1.16b
	add	v4.4s, v4.4s, v16.4s
	ldr	q1, [sp, #368]                  // 16-byte Folded Reload
	add	v7.4s, v7.4s, v16.4s
	add	v1.4s, v1.4s, v16.4s
	orr	v0.16b, v2.16b, v0.16b
	add	v2.4s, v26.4s, v16.4s
	stp	q5, q4, [x11, #-128]
	ldp	q4, q3, [sp, #800]              // 32-byte Folded Reload
	ext	v5.16b, v6.16b, v6.16b, #8
	stp	q7, q1, [x11, #-96]
	add	v7.4s, v31.4s, v16.4s
	add	v1.4s, v24.4s, v16.4s
	add	v3.4s, v3.4s, v16.4s
	add	v4.4s, v4.4s, v16.4s
	stp	q7, q1, [x11, #-32]
	add	v1.4s, v21.4s, v16.4s
	stp	q3, q4, [x11, #-64]
	add	v3.4s, v23.4s, v16.4s
	orr	v4.8b, v6.8b, v5.8b
	ext	v5.16b, v0.16b, v0.16b, #8
	fmov	x15, d4
	add	v4.4s, v25.4s, v16.4s
	stp	q2, q3, [x11]
	add	v2.4s, v19.4s, v16.4s
	add	v3.4s, v20.4s, v16.4s
	orr	v0.8b, v0.8b, v5.8b
	and	x15, x16, x15
	stp	q1, q2, [x11, #32]
	add	v1.4s, v18.4s, v16.4s
	add	v2.4s, v17.4s, v16.4s
	fmov	x17, d0
	stp	q3, q4, [x11, #64]
	stp	q1, q2, [x11, #96]
	and	x15, x15, x17
	add	x11, x11, #256
	str	x15, [x6], #8
	b.lt	.LBB0_2
// %bb.3:
	add	sp, sp, #832
	ldp	d9, d8, [sp, #48]               // 16-byte Folded Reload
	ldr	x29, [sp, #64]                  // 8-byte Folded Reload
	ldp	d11, d10, [sp, #32]             // 16-byte Folded Reload
	ldp	d13, d12, [sp, #16]             // 16-byte Folded Reload
	ldp	d15, d14, [sp], #80             // 16-byte Folded Reload
.LBB0_4:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
