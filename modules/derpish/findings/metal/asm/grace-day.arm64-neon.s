	.text
	.file	"grace-day-k.c"
	.section	.rodata.cst16,"aM",@progbits,16
	.p2align	4, 0x0                          // -- Begin function derpish
.LCPI0_0:
	.xword	1                               // 0x1
	.xword	2                               // 0x2
.LCPI0_1:
	.xword	4                               // 0x4
	.xword	8                               // 0x8
.LCPI0_2:
	.xword	16                              // 0x10
	.xword	32                              // 0x20
.LCPI0_3:
	.xword	64                              // 0x40
	.xword	128                             // 0x80
.LCPI0_4:
	.xword	1024                            // 0x400
	.xword	2048                            // 0x800
.LCPI0_5:
	.xword	256                             // 0x100
	.xword	512                             // 0x200
.LCPI0_6:
	.xword	4096                            // 0x1000
	.xword	8192                            // 0x2000
.LCPI0_7:
	.xword	16384                           // 0x4000
	.xword	32768                           // 0x8000
.LCPI0_8:
	.xword	262144                          // 0x40000
	.xword	524288                          // 0x80000
.LCPI0_9:
	.xword	65536                           // 0x10000
	.xword	131072                          // 0x20000
.LCPI0_10:
	.xword	1048576                         // 0x100000
	.xword	2097152                         // 0x200000
.LCPI0_11:
	.xword	4194304                         // 0x400000
	.xword	8388608                         // 0x800000
.LCPI0_12:
	.xword	67108864                        // 0x4000000
	.xword	134217728                       // 0x8000000
.LCPI0_13:
	.xword	16777216                        // 0x1000000
	.xword	33554432                        // 0x2000000
.LCPI0_14:
	.xword	268435456                       // 0x10000000
	.xword	536870912                       // 0x20000000
.LCPI0_15:
	.xword	1073741824                      // 0x40000000
	.xword	2147483648                      // 0x80000000
.LCPI0_16:
	.xword	17179869184                     // 0x400000000
	.xword	34359738368                     // 0x800000000
.LCPI0_17:
	.xword	4294967296                      // 0x100000000
	.xword	8589934592                      // 0x200000000
.LCPI0_18:
	.xword	68719476736                     // 0x1000000000
	.xword	137438953472                    // 0x2000000000
.LCPI0_19:
	.xword	274877906944                    // 0x4000000000
	.xword	549755813888                    // 0x8000000000
.LCPI0_20:
	.xword	4398046511104                   // 0x40000000000
	.xword	8796093022208                   // 0x80000000000
.LCPI0_21:
	.xword	1099511627776                   // 0x10000000000
	.xword	2199023255552                   // 0x20000000000
.LCPI0_22:
	.xword	17592186044416                  // 0x100000000000
	.xword	35184372088832                  // 0x200000000000
.LCPI0_23:
	.xword	70368744177664                  // 0x400000000000
	.xword	140737488355328                 // 0x800000000000
.LCPI0_24:
	.xword	1125899906842624                // 0x4000000000000
	.xword	2251799813685248                // 0x8000000000000
.LCPI0_25:
	.xword	281474976710656                 // 0x1000000000000
	.xword	562949953421312                 // 0x2000000000000
.LCPI0_26:
	.xword	4503599627370496                // 0x10000000000000
	.xword	9007199254740992                // 0x20000000000000
.LCPI0_27:
	.xword	18014398509481984               // 0x40000000000000
	.xword	36028797018963968               // 0x80000000000000
.LCPI0_28:
	.xword	288230376151711744              // 0x400000000000000
	.xword	576460752303423488              // 0x800000000000000
.LCPI0_29:
	.xword	72057594037927936               // 0x100000000000000
	.xword	144115188075855872              // 0x200000000000000
.LCPI0_30:
	.xword	1152921504606846976             // 0x1000000000000000
	.xword	2305843009213693952             // 0x2000000000000000
.LCPI0_31:
	.xword	4611686018427387904             // 0x4000000000000000
	.xword	-9223372036854775808            // 0x8000000000000000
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
	sub	sp, sp, #560
	adrp	x9, .LCPI0_0
	adrp	x10, .LCPI0_1
	movi	v7.4s, #128, lsl #24
	ldr	q0, [x9, :lo12:.LCPI0_0]
	adrp	x9, .LCPI0_2
	movi	v14.2d, #0xffffffffffffffff
	adrp	x11, .LCPI0_31
	mov	x8, xzr
	mov	x12, x4
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_1]
	adrp	x10, .LCPI0_3
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_2]
	adrp	x9, .LCPI0_4
	str	q0, [sp, #464]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_3]
	adrp	x10, .LCPI0_6
	str	q0, [sp, #448]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_4]
	adrp	x9, .LCPI0_5
	str	q0, [sp, #432]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_5]
	adrp	x9, .LCPI0_7
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_6]
	adrp	x10, .LCPI0_9
	str	q0, [sp, #400]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_7]
	adrp	x9, .LCPI0_8
	str	q0, [sp, #384]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_8]
	adrp	x9, .LCPI0_10
	str	q0, [sp, #368]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_9]
	adrp	x10, .LCPI0_12
	str	q0, [sp, #352]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_10]
	adrp	x9, .LCPI0_11
	str	q0, [sp, #336]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_11]
	adrp	x9, .LCPI0_13
	str	q0, [sp, #320]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_12]
	adrp	x10, .LCPI0_15
	str	q0, [sp, #304]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_13]
	adrp	x9, .LCPI0_14
	str	q0, [sp, #288]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_14]
	adrp	x9, .LCPI0_16
	str	q0, [sp, #272]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_15]
	adrp	x10, .LCPI0_18
	str	q0, [sp, #256]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_16]
	adrp	x9, .LCPI0_17
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_17]
	adrp	x9, .LCPI0_19
	str	q0, [sp, #224]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_18]
	adrp	x10, .LCPI0_21
	str	q0, [sp, #208]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_19]
	adrp	x9, .LCPI0_20
	str	q0, [sp, #192]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_20]
	adrp	x9, .LCPI0_22
	str	q0, [sp, #176]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_21]
	adrp	x10, .LCPI0_24
	str	q0, [sp, #160]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_22]
	adrp	x9, .LCPI0_23
	str	q0, [sp, #144]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_23]
	adrp	x9, .LCPI0_25
	str	q0, [sp, #128]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_24]
	adrp	x10, .LCPI0_27
	str	q0, [sp, #112]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_25]
	adrp	x9, .LCPI0_26
	str	q0, [sp, #96]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_26]
	adrp	x9, .LCPI0_28
	str	q0, [sp, #80]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_27]
	adrp	x10, .LCPI0_30
	str	q0, [sp, #64]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_28]
	adrp	x9, .LCPI0_29
	str	q0, [sp, #48]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_29]
	add	x9, x0, #128
	str	q0, [sp, #32]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_30]
	add	x10, x7, #128
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_31]
	mov	x11, #-1                        // =0xffffffffffffffff
	str	q0, [sp]                        // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q16, q2, [x9, #-128]
	lsl	x13, x11, x12
	ldp	q1, q0, [x9, #-96]
	cmp	x12, #63
	ldp	q19, q17, [x9, #-64]
	csinv	x13, x11, x13, gt
	cmeq	v4.4s, v16.4s, v7.4s
	cmeq	v6.4s, v2.4s, v7.4s
	ldr	q5, [sp, #64]                   // 16-byte Folded Reload
	stp	q1, q2, [sp, #528]              // 32-byte Folded Spill
	cmeq	v18.4s, v1.4s, v7.4s
	cmeq	v20.4s, v0.4s, v7.4s
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldp	q0, q1, [sp, #480]              // 32-byte Folded Reload
	ushll2	v21.2d, v4.4s, #0
	ushll	v4.2d, v4.2s, #0
	ushll2	v22.2d, v6.4s, #0
	ushll	v24.2d, v6.2s, #0
	ushll	v25.2d, v18.2s, #0
	ushll2	v18.2d, v18.4s, #0
	cmeq	v23.4s, v19.4s, v7.4s
	ushll2	v26.2d, v20.4s, #0
	ushll	v27.2d, v20.2s, #0
	bic	v28.16b, v1.16b, v4.16b
	bic	v29.16b, v0.16b, v21.16b
	cmeq	v8.4s, v17.4s, v7.4s
	ldp	q0, q1, [sp, #448]              // 32-byte Folded Reload
	add	x8, x8, #64
	ushll	v9.2d, v23.2s, #0
	ldp	q6, q4, [x9, #96]
	ushll	v10.2d, v8.2s, #0
	ldr	x14, [x1], #8
	bic	v24.16b, v1.16b, v24.16b
	bic	v30.16b, v0.16b, v22.16b
	cmp	x8, x4
	ldp	q0, q1, [sp, #416]              // 32-byte Folded Reload
	sub	x12, x12, #64
	ldp	q22, q21, [x9]
	orr	v29.16b, v30.16b, v29.16b
	ushll2	v30.2d, v23.4s, #0
	orr	v28.16b, v24.16b, v28.16b
	bic	v31.16b, v1.16b, v18.16b
	bic	v25.16b, v0.16b, v25.16b
	ldp	q0, q1, [sp, #384]              // 32-byte Folded Reload
	cmeq	v15.4s, v22.4s, v7.4s
	ldp	q24, q23, [x9, #-32]
	ldp	q20, q18, [x9, #64]
	bic	v27.16b, v1.16b, v27.16b
	bic	v26.16b, v0.16b, v26.16b
	ldp	q0, q1, [sp, #352]              // 32-byte Folded Reload
	cmeq	v11.4s, v24.4s, v7.4s
	cmeq	v12.4s, v23.4s, v7.4s
	ldr	x15, [x3], #8
	orr	v31.16b, v26.16b, v31.16b
	ushll2	v26.2d, v8.4s, #0
	orr	v8.16b, v27.16b, v25.16b
	bic	v30.16b, v1.16b, v30.16b
	bic	v9.16b, v0.16b, v9.16b
	and	x14, x14, x15
	ldp	q0, q1, [sp, #320]              // 32-byte Folded Reload
	and	x13, x14, x13
	orr	v27.16b, v31.16b, v29.16b
	ushll	v29.2d, v11.2s, #0
	orr	v28.16b, v8.16b, v28.16b
	ushll	v8.2d, v12.2s, #0
	ushll2	v31.2d, v11.4s, #0
	ushll2	v11.2d, v12.4s, #0
	bic	v10.16b, v1.16b, v10.16b
	bic	v13.16b, v0.16b, v26.16b
	sshll2	v12.2d, v15.4s, #0
	ldp	q0, q1, [sp, #288]              // 32-byte Folded Reload
	ldp	q26, q25, [x9, #32]
	add	x9, x9, #256
	orr	v9.16b, v10.16b, v9.16b
	sshll	v10.2d, v15.2s, #0
	orr	v30.16b, v13.16b, v30.16b
	bic	v29.16b, v0.16b, v29.16b
	ldr	q0, [sp, #272]                  // 16-byte Folded Reload
	cmeq	v13.4s, v21.4s, v7.4s
	bic	v31.16b, v1.16b, v31.16b
	cmeq	v15.4s, v25.4s, v7.4s
	cmeq	v1.4s, v20.4s, v7.4s
	bic	v8.16b, v0.16b, v8.16b
	ldr	q0, [sp, #224]                  // 16-byte Folded Reload
	orr	v29.16b, v29.16b, v9.16b
	bic	v10.16b, v0.16b, v10.16b
	ldp	q0, q2, [sp, #240]              // 32-byte Folded Reload
	orr	v30.16b, v31.16b, v30.16b
	sshll	v31.2d, v13.2s, #0
	sshll2	v9.2d, v15.4s, #0
	orr	v28.16b, v29.16b, v28.16b
	bic	v11.16b, v2.16b, v11.16b
	bic	v12.16b, v0.16b, v12.16b
	sshll2	v2.2d, v13.4s, #0
	ldp	q3, q0, [sp, #192]              // 32-byte Folded Reload
	sshll	v13.2d, v15.2s, #0
	orr	v8.16b, v10.16b, v8.16b
	sshll2	v10.2d, v1.4s, #0
	sshll	v1.2d, v1.2s, #0
	orr	v11.16b, v12.16b, v11.16b
	cmeq	v12.4s, v18.4s, v7.4s
	cmeq	v15.4s, v26.4s, v7.4s
	bic	v2.16b, v3.16b, v2.16b
	bic	v31.16b, v0.16b, v31.16b
	orr	v27.16b, v30.16b, v27.16b
	ldp	q0, q3, [sp, #112]              // 32-byte Folded Reload
	ldr	q30, [sp]                       // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v11.16b
	sshll2	v11.2d, v12.4s, #0
	sshll	v12.2d, v12.2s, #0
	bic	v9.16b, v3.16b, v9.16b
	ldr	q3, [sp, #144]                  // 16-byte Folded Reload
	bic	v10.16b, v0.16b, v10.16b
	cmeq	v0.4s, v6.4s, v7.4s
	orr	v31.16b, v31.16b, v8.16b
	bic	v13.16b, v3.16b, v13.16b
	ldr	q3, [sp, #96]                   // 16-byte Folded Reload
	orr	v9.16b, v10.16b, v9.16b
	bic	v10.16b, v5.16b, v11.16b
	cmeq	v5.4s, v4.4s, v7.4s
	bic	v1.16b, v3.16b, v1.16b
	sshll2	v11.2d, v0.4s, #0
	sshll	v0.2d, v0.2s, #0
	sshll	v3.2d, v15.2s, #0
	sshll2	v15.2d, v15.4s, #0
	add	v4.4s, v4.4s, v14.4s
	orr	v9.16b, v10.16b, v9.16b
	ldr	q10, [sp, #48]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v13.16b
	ldr	q13, [sp, #80]                  // 16-byte Folded Reload
	bic	v10.16b, v10.16b, v11.16b
	sshll2	v11.2d, v5.4s, #0
	sshll	v5.2d, v5.2s, #0
	bic	v12.16b, v13.16b, v12.16b
	ldp	q13, q8, [sp, #160]             // 32-byte Folded Reload
	orr	v29.16b, v10.16b, v9.16b
	bic	v30.16b, v30.16b, v11.16b
	orr	v1.16b, v12.16b, v1.16b
	ldr	q12, [sp, #32]                  // 16-byte Folded Reload
	bic	v8.16b, v8.16b, v15.16b
	bic	v3.16b, v13.16b, v3.16b
	bic	v0.16b, v12.16b, v0.16b
	orr	v2.16b, v8.16b, v2.16b
	orr	v3.16b, v3.16b, v31.16b
	orr	v0.16b, v0.16b, v1.16b
	ldr	q1, [sp, #16]                   // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v27.16b
	orr	v27.16b, v30.16b, v29.16b
	bic	v1.16b, v1.16b, v5.16b
	add	v5.4s, v16.4s, v14.4s
	ldp	q29, q16, [sp, #528]            // 32-byte Folded Reload
	orr	v3.16b, v3.16b, v28.16b
	add	v29.4s, v29.4s, v14.4s
	add	v16.4s, v16.4s, v14.4s
	orr	v2.16b, v27.16b, v2.16b
	orr	v0.16b, v1.16b, v0.16b
	ldr	q1, [sp, #512]                  // 16-byte Folded Reload
	add	v1.4s, v1.4s, v14.4s
	stp	q5, q16, [x10, #-128]
	add	v5.4s, v19.4s, v14.4s
	add	v16.4s, v17.4s, v14.4s
	orr	v0.16b, v0.16b, v3.16b
	add	v3.4s, v24.4s, v14.4s
	stp	q29, q1, [x10, #-96]
	add	v1.4s, v23.4s, v14.4s
	stp	q5, q16, [x10, #-64]
	add	v5.4s, v22.4s, v14.4s
	orr	v0.16b, v0.16b, v2.16b
	add	v2.4s, v21.4s, v14.4s
	stp	q3, q1, [x10, #-32]
	add	v3.4s, v26.4s, v14.4s
	add	v1.4s, v25.4s, v14.4s
	stp	q5, q2, [x10]
	ext	v5.16b, v0.16b, v0.16b, #8
	add	v2.4s, v18.4s, v14.4s
	stp	q3, q1, [x10, #32]
	add	v1.4s, v20.4s, v14.4s
	add	v3.4s, v6.4s, v14.4s
	orr	v0.8b, v0.8b, v5.8b
	stp	q1, q2, [x10, #64]
	fmov	x15, d0
	stp	q3, q4, [x10, #96]
	add	x10, x10, #256
	and	x13, x13, x15
	str	x13, [x6], #8
	b.lt	.LBB0_2
// %bb.3:
	add	sp, sp, #560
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
