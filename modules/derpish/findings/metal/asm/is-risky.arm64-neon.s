	.text
	.file	"is-risky-k.c"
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
	subs	x8, x2, #1
	b.lt	.LBB0_4
// %bb.1:
	stp	d15, d14, [sp, #-80]!           // 16-byte Folded Spill
	stp	d13, d12, [sp, #16]             // 16-byte Folded Spill
	stp	d11, d10, [sp, #32]             // 16-byte Folded Spill
	stp	d9, d8, [sp, #48]               // 16-byte Folded Spill
	str	x29, [sp, #64]                  // 8-byte Folded Spill
	sub	sp, sp, #608
	adrp	x9, .LCPI0_0
	adrp	x10, .LCPI0_1
	adrp	x11, .LCPI0_2
	ldr	q0, [x9, :lo12:.LCPI0_0]
	adrp	x9, .LCPI0_3
	lsr	x8, x8, #6
	str	q0, [sp, #176]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_1]
	adrp	x10, .LCPI0_4
	add	x8, x8, #1
	str	q0, [sp, #160]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_2]
	adrp	x11, .LCPI0_31
	str	q0, [sp, #144]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_3]
	adrp	x9, .LCPI0_5
	str	q0, [sp, #128]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_4]
	adrp	x10, .LCPI0_7
	str	q0, [sp, #112]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_5]
	adrp	x9, .LCPI0_6
	str	q0, [sp, #96]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_6]
	adrp	x9, .LCPI0_8
	str	q0, [sp, #592]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_7]
	adrp	x10, .LCPI0_10
	str	q0, [sp, #576]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_8]
	adrp	x9, .LCPI0_9
	str	q0, [sp, #560]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_9]
	adrp	x9, .LCPI0_11
	str	q0, [sp, #80]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_10]
	adrp	x10, .LCPI0_13
	str	q0, [sp, #544]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_11]
	adrp	x9, .LCPI0_12
	str	q0, [sp, #528]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_12]
	adrp	x9, .LCPI0_14
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_13]
	adrp	x10, .LCPI0_16
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_14]
	adrp	x9, .LCPI0_15
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_15]
	adrp	x9, .LCPI0_17
	str	q0, [sp, #464]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_16]
	adrp	x10, .LCPI0_19
	str	q0, [sp, #448]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_17]
	adrp	x9, .LCPI0_18
	str	q0, [sp, #432]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_18]
	adrp	x9, .LCPI0_20
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_19]
	adrp	x10, .LCPI0_22
	str	q0, [sp, #400]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_20]
	adrp	x9, .LCPI0_21
	str	q0, [sp, #384]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_21]
	adrp	x9, .LCPI0_23
	str	q0, [sp, #368]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_22]
	adrp	x10, .LCPI0_25
	str	q0, [sp, #352]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_23]
	adrp	x9, .LCPI0_24
	str	q0, [sp, #336]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_24]
	adrp	x9, .LCPI0_26
	str	q0, [sp, #320]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_25]
	adrp	x10, .LCPI0_28
	str	q0, [sp, #304]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_26]
	adrp	x9, .LCPI0_27
	str	q0, [sp, #64]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_27]
	adrp	x9, .LCPI0_29
	str	q0, [sp, #288]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_28]
	adrp	x10, .LCPI0_30
	str	q0, [sp, #48]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_29]
	add	x9, x0, #128
	ldr	q13, [sp, #48]                  // 16-byte Folded Reload
	str	q0, [sp, #32]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_30]
	mov	x10, #-1                        // =0xffffffffffffffff
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_31]
	str	q0, [sp]                        // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q19, q20, [x9, #-128]
	lsl	x11, x10, x2
	ldp	q25, q24, [x9, #-96]
	cmp	x2, #63
	ldr	q0, [x9, #64]
	ldp	q23, q22, [x9, #-64]
	cmeq	v4.4s, v19.4s, #0
	cmeq	v3.4s, v20.4s, #0
	ldr	q15, [sp, #64]                  // 16-byte Folded Reload
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	cmeq	v26.4s, v0.4s, #0
	cmeq	v6.4s, v24.4s, #0
	ldp	q17, q0, [x9]
	cmeq	v16.4s, v25.4s, #0
	ushll2	v30.2d, v4.4s, #0
	ushll	v4.2d, v4.2s, #0
	ushll	v29.2d, v3.2s, #0
	ldp	q5, q14, [sp, #16]              // 32-byte Folded Reload
	ushll2	v3.2d, v3.4s, #0
	str	q0, [sp, #224]                  // 16-byte Folded Spill
	cmeq	v7.4s, v0.4s, #0
	ushll2	v31.2d, v6.4s, #0
	ldp	q0, q1, [sp, #304]              // 32-byte Folded Reload
	cmeq	v2.4s, v22.4s, #0
	and	v10.16b, v4.16b, v5.16b
	ldr	q4, [sp]                        // 16-byte Folded Reload
	ushll2	v8.2d, v16.4s, #0
	ushll	v16.2d, v16.2s, #0
	cmeq	v9.4s, v23.4s, #0
	and	v3.16b, v3.16b, v14.16b
	and	v30.16b, v30.16b, v4.16b
	and	v31.16b, v31.16b, v0.16b
	ldr	q0, [sp, #288]                  // 16-byte Folded Reload
	ushll	v28.2d, v2.2s, #0
	ldp	q21, q18, [x9, #-32]
	and	v16.16b, v16.16b, v0.16b
	ldr	q0, [sp, #384]                  // 16-byte Folded Reload
	ushll	v6.2d, v6.2s, #0
	orr	v3.16b, v3.16b, v30.16b
	ushll	v30.2d, v9.2s, #0
	ushll2	v2.2d, v2.4s, #0
	and	v28.16b, v28.16b, v0.16b
	ldr	q0, [sp, #336]                  // 16-byte Folded Reload
	cmeq	v27.4s, v21.4s, #0
	and	v11.16b, v6.16b, v1.16b
	and	v29.16b, v29.16b, v13.16b
	and	v8.16b, v8.16b, v15.16b
	and	v30.16b, v30.16b, v0.16b
	ldr	q0, [sp, #368]                  // 16-byte Folded Reload
	ushll2	v9.2d, v9.4s, #0
	ldp	q1, q6, [x9, #32]
	bic	v19.4s, #1
	and	v2.16b, v2.16b, v0.16b
	ldr	q0, [sp, #352]                  // 16-byte Folded Reload
	orr	v16.16b, v11.16b, v16.16b
	ushll	v11.2d, v27.2s, #0
	orr	v29.16b, v29.16b, v10.16b
	cmeq	v10.4s, v17.4s, #0
	orr	v31.16b, v31.16b, v8.16b
	and	v9.16b, v9.16b, v0.16b
	ldr	q0, [sp, #400]                  // 16-byte Folded Reload
	ushll2	v27.2d, v27.4s, #0
	cmeq	v8.4s, v18.4s, #0
	orr	v28.16b, v28.16b, v30.16b
	and	v11.16b, v11.16b, v0.16b
	ldr	q0, [sp, #416]                  // 16-byte Folded Reload
	orr	v29.16b, v16.16b, v29.16b
	orr	v3.16b, v31.16b, v3.16b
	sshll2	v31.2d, v10.4s, #0
	orr	v2.16b, v2.16b, v9.16b
	and	v27.16b, v27.16b, v0.16b
	ldr	q0, [sp, #480]                  // 16-byte Folded Reload
	ushll2	v16.2d, v8.4s, #0
	ushll	v8.2d, v8.2s, #0
	sshll2	v9.2d, v7.4s, #0
	sshll	v10.2d, v10.2s, #0
	and	v31.16b, v31.16b, v0.16b
	ldr	q0, [sp, #432]                  // 16-byte Folded Reload
	orr	v28.16b, v11.16b, v28.16b
	orr	v27.16b, v27.16b, v2.16b
	cmeq	v30.4s, v6.4s, #0
	sshll	v7.2d, v7.2s, #0
	and	v12.16b, v16.16b, v0.16b
	ldp	q0, q2, [sp, #448]              // 32-byte Folded Reload
	str	q1, [sp, #208]                  // 16-byte Folded Spill
	sshll	v11.2d, v26.2s, #0
	sshll2	v26.2d, v26.4s, #0
	ldr	q16, [x9, #80]
	bic	v25.4s, #1
	bic	v20.4s, #1
	and	v8.16b, v8.16b, v0.16b
	ldr	q0, [sp, #496]                  // 16-byte Folded Reload
	and	v10.16b, v10.16b, v2.16b
	orr	v2.16b, v28.16b, v29.16b
	orr	v31.16b, v31.16b, v12.16b
	sshll	v12.2d, v30.2s, #0
	and	v9.16b, v9.16b, v0.16b
	orr	v0.16b, v27.16b, v3.16b
	cmeq	v28.4s, v16.4s, #0
	orr	v29.16b, v10.16b, v8.16b
	cmeq	v8.4s, v1.4s, #0
	sshll2	v30.2d, v30.4s, #0
	bic	v24.4s, #1
	bic	v23.4s, #1
	csinv	x11, x10, x11, gt
	stp	q0, q2, [sp, #256]              // 32-byte Folded Spill
	ldr	q0, [sp, #512]                  // 16-byte Folded Reload
	orr	v27.16b, v9.16b, v31.16b
	sshll	v31.2d, v8.2s, #0
	sshll2	v8.2d, v8.4s, #0
	bic	v22.4s, #1
	and	v10.16b, v7.16b, v0.16b
	ldp	q0, q1, [sp, #560]              // 32-byte Folded Reload
	ldp	q3, q2, [sp, #80]               // 32-byte Folded Reload
	ldr	q7, [x9, #96]
	bic	v21.4s, #1
	bic	v18.4s, #1
	bic	v17.4s, #1
	and	v12.16b, v12.16b, v0.16b
	ldr	q0, [sp, #592]                  // 16-byte Folded Reload
	and	v11.16b, v11.16b, v1.16b
	orr	v29.16b, v10.16b, v29.16b
	sshll	v10.2d, v28.2s, #0
	sshll2	v28.2d, v28.4s, #0
	and	v26.16b, v26.16b, v0.16b
	ldp	q0, q1, [sp, #528]              // 32-byte Folded Reload
	orr	v9.16b, v11.16b, v12.16b
	and	v30.16b, v30.16b, v3.16b
	bic	v6.4s, #1
	and	v28.16b, v28.16b, v2.16b
	bic	v16.4s, #1
	sub	x8, x8, #1
	and	v31.16b, v31.16b, v0.16b
	movi	v0.4s, #2
	and	v8.16b, v8.16b, v1.16b
	orr	v26.16b, v26.16b, v30.16b
	ldr	x12, [x1], #8
	sub	x2, x2, #64
	orr	v1.16b, v31.16b, v29.16b
	cmeq	v11.4s, v19.4s, v0.4s
	cmeq	v31.4s, v25.4s, v0.4s
	ldr	q19, [sp, #112]                 // 16-byte Folded Reload
	cmeq	v30.4s, v20.4s, v0.4s
	orr	v20.16b, v8.16b, v27.16b
	cmeq	v24.4s, v24.4s, v0.4s
	and	v10.16b, v10.16b, v19.16b
	str	q1, [sp, #192]                  // 16-byte Folded Spill
	ldr	q1, [sp, #288]                  // 16-byte Folded Reload
	ushll	v29.2d, v11.2s, #0
	ushll2	v27.2d, v11.4s, #0
	ushll	v8.2d, v31.2s, #0
	orr	v25.16b, v28.16b, v26.16b
	ushll2	v31.2d, v31.4s, #0
	cmeq	v23.4s, v23.4s, v0.4s
	orr	v26.16b, v10.16b, v9.16b
	ushll2	v9.2d, v24.4s, #0
	ushll	v24.2d, v24.2s, #0
	and	v28.16b, v29.16b, v5.16b
	ushll2	v29.2d, v30.4s, #0
	ushll	v30.2d, v30.2s, #0
	and	v27.16b, v27.16b, v4.16b
	and	v8.16b, v8.16b, v1.16b
	cmeq	v10.4s, v7.4s, #0
	ldp	q1, q4, [sp, #304]              // 32-byte Folded Reload
	and	v31.16b, v31.16b, v15.16b
	and	v30.16b, v30.16b, v13.16b
	and	v29.16b, v29.16b, v14.16b
	cmeq	v22.4s, v22.4s, v0.4s
	ldp	q15, q14, [sp, #128]            // 32-byte Folded Reload
	cmeq	v18.4s, v18.4s, v0.4s
	and	v24.16b, v24.16b, v4.16b
	and	v9.16b, v9.16b, v1.16b
	cmeq	v6.4s, v6.4s, v0.4s
	orr	v28.16b, v30.16b, v28.16b
	ldp	q1, q4, [sp, #336]              // 32-byte Folded Reload
	sshll2	v30.2d, v10.4s, #0
	orr	v27.16b, v29.16b, v27.16b
	sshll	v29.2d, v10.2s, #0
	orr	v24.16b, v24.16b, v8.16b
	ushll2	v8.2d, v23.4s, #0
	ushll	v23.2d, v23.2s, #0
	orr	v31.16b, v9.16b, v31.16b
	ushll2	v9.2d, v22.4s, #0
	ushll	v22.2d, v22.2s, #0
	and	v30.16b, v30.16b, v14.16b
	cmeq	v10.4s, v21.4s, v0.4s
	and	v29.16b, v29.16b, v15.16b
	and	v8.16b, v8.16b, v4.16b
	and	v11.16b, v23.16b, v1.16b
	orr	v24.16b, v24.16b, v28.16b
	ldp	q1, q4, [sp, #368]              // 32-byte Folded Reload
	orr	v23.16b, v31.16b, v27.16b
	ushll2	v28.2d, v10.4s, #0
	orr	v21.16b, v29.16b, v26.16b
	ushll2	v29.2d, v18.4s, #0
	ushll	v18.2d, v18.2s, #0
	cmeq	v26.4s, v17.4s, v0.4s
	cmeq	v16.4s, v16.4s, v0.4s
	and	v12.16b, v22.16b, v4.16b
	and	v9.16b, v9.16b, v1.16b
	orr	v22.16b, v30.16b, v25.16b
	ldp	q1, q5, [sp, #400]              // 32-byte Folded Reload
	ushll	v25.2d, v10.2s, #0
	sshll	v30.2d, v26.2s, #0
	sshll2	v26.2d, v26.4s, #0
	bic	v7.4s, #1
	orr	v27.16b, v12.16b, v11.16b
	orr	v17.16b, v9.16b, v8.16b
	and	v25.16b, v25.16b, v1.16b
	ldp	q4, q1, [sp, #224]              // 32-byte Folded Reload
	cmeq	v7.4s, v7.4s, v0.4s
	bic	v4.4s, #1
	orr	v25.16b, v25.16b, v27.16b
	and	v27.16b, v28.16b, v5.16b
	bic	v1.4s, #1
	cmeq	v5.4s, v4.4s, v0.4s
	ldr	q4, [sp, #448]                  // 16-byte Folded Reload
	orr	v17.16b, v27.16b, v17.16b
	sshll2	v27.2d, v6.4s, #0
	sshll	v6.2d, v6.2s, #0
	and	v18.16b, v18.16b, v4.16b
	ldr	q4, [sp, #432]                  // 16-byte Folded Reload
	orr	v17.16b, v17.16b, v23.16b
	and	v28.16b, v29.16b, v4.16b
	ldr	q4, [sp, #464]                  // 16-byte Folded Reload
	and	v27.16b, v27.16b, v3.16b
	ldr	q3, [sp, #592]                  // 16-byte Folded Reload
	and	v29.16b, v30.16b, v4.16b
	ldr	q4, [sp, #480]                  // 16-byte Folded Reload
	cmeq	v30.4s, v1.4s, v0.4s
	orr	v1.16b, v25.16b, v24.16b
	sshll2	v24.2d, v5.4s, #0
	sshll	v5.2d, v5.2s, #0
	and	v26.16b, v26.16b, v4.16b
	ldr	q4, [sp, #496]                  // 16-byte Folded Reload
	ldr	q25, [x9, #112]
	orr	v18.16b, v29.16b, v18.16b
	sshll	v29.2d, v30.2s, #0
	add	x9, x9, #256
	and	v24.16b, v24.16b, v4.16b
	ldr	q4, [sp, #208]                  // 16-byte Folded Reload
	orr	v26.16b, v26.16b, v28.16b
	sshll2	v28.2d, v30.4s, #0
	bic	v4.4s, #1
	and	v28.16b, v28.16b, v3.16b
	ldr	q3, [sp, #512]                  // 16-byte Folded Reload
	orr	v24.16b, v24.16b, v26.16b
	sshll2	v26.2d, v16.4s, #0
	cmeq	v4.4s, v4.4s, v0.4s
	sshll	v16.2d, v16.2s, #0
	and	v5.16b, v5.16b, v3.16b
	ldr	q3, [sp, #560]                  // 16-byte Folded Reload
	orr	v27.16b, v28.16b, v27.16b
	cmeq	v28.4s, v25.4s, #0
	bic	v25.4s, #1
	and	v6.16b, v6.16b, v3.16b
	ldr	q3, [sp, #576]                  // 16-byte Folded Reload
	and	v26.16b, v26.16b, v2.16b
	orr	v5.16b, v5.16b, v18.16b
	sshll	v18.2d, v4.2s, #0
	sshll2	v4.2d, v4.4s, #0
	and	v29.16b, v29.16b, v3.16b
	cmeq	v25.4s, v25.4s, v0.4s
	and	v16.16b, v16.16b, v19.16b
	ldp	q0, q2, [sp, #528]              // 32-byte Folded Reload
	orr	v26.16b, v26.16b, v27.16b
	sshll2	v27.2d, v28.4s, #0
	sshll	v28.2d, v28.2s, #0
	orr	v6.16b, v29.16b, v6.16b
	sshll	v29.2d, v7.2s, #0
	sshll2	v7.2d, v7.4s, #0
	and	v4.16b, v4.16b, v2.16b
	and	v18.16b, v18.16b, v0.16b
	ldr	q2, [sp, #192]                  // 16-byte Folded Reload
	ldp	q0, q3, [sp, #256]              // 32-byte Folded Reload
	orr	v6.16b, v16.16b, v6.16b
	and	v16.16b, v29.16b, v15.16b
	and	v7.16b, v7.16b, v14.16b
	orr	v4.16b, v4.16b, v24.16b
	ldp	q24, q23, [sp, #160]            // 32-byte Folded Reload
	sshll2	v29.2d, v25.4s, #0
	sshll	v25.2d, v25.2s, #0
	orr	v5.16b, v18.16b, v5.16b
	orr	v6.16b, v16.16b, v6.16b
	orr	v7.16b, v7.16b, v26.16b
	orr	v2.16b, v2.16b, v3.16b
	and	v16.16b, v28.16b, v23.16b
	and	v18.16b, v27.16b, v24.16b
	orr	v3.16b, v20.16b, v0.16b
	and	v23.16b, v25.16b, v23.16b
	and	v24.16b, v29.16b, v24.16b
	orr	v1.16b, v5.16b, v1.16b
	orr	v4.16b, v4.16b, v17.16b
	orr	v18.16b, v18.16b, v22.16b
	orr	v16.16b, v16.16b, v21.16b
	orr	v5.16b, v24.16b, v7.16b
	orr	v6.16b, v23.16b, v6.16b
	orr	v3.16b, v18.16b, v3.16b
	orr	v2.16b, v16.16b, v2.16b
	orr	v4.16b, v5.16b, v4.16b
	orr	v1.16b, v6.16b, v1.16b
	orr	v2.16b, v2.16b, v3.16b
	orr	v1.16b, v1.16b, v4.16b
	ext	v3.16b, v2.16b, v2.16b, #8
	ext	v4.16b, v1.16b, v1.16b, #8
	orr	v2.8b, v2.8b, v3.8b
	orr	v1.8b, v1.8b, v4.8b
	fmov	x13, d2
	fmov	x14, d1
	orr	x13, x12, x13
	and	x13, x13, x11
	and	x11, x11, x14
	and	x11, x11, x12
	str	x13, [x4], #8
	str	x11, [x3], #8
	cbnz	x8, .LBB0_2
// %bb.3:
	add	sp, sp, #608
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
