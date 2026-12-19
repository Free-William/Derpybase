	.text
	.file	"action-roll-k.c"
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
	stp	d15, d14, [sp, #-144]!          // 16-byte Folded Spill
	stp	d13, d12, [sp, #16]             // 16-byte Folded Spill
	stp	d11, d10, [sp, #32]             // 16-byte Folded Spill
	stp	d9, d8, [sp, #48]               // 16-byte Folded Spill
	stp	x29, x27, [sp, #64]             // 16-byte Folded Spill
	stp	x26, x25, [sp, #80]             // 16-byte Folded Spill
	stp	x24, x23, [sp, #96]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #112]            // 16-byte Folded Spill
	stp	x20, x19, [sp, #128]            // 16-byte Folded Spill
	sub	sp, sp, #1504
	ldr	x8, [sp, #1664]
	cmp	x8, #1
	b.lt	.LBB0_5
// %bb.1:
	adrp	x16, .LCPI0_0
	adrp	x17, .LCPI0_1
	adrp	x18, .LCPI0_4
	ldr	q0, [x16, :lo12:.LCPI0_0]
	adrp	x16, .LCPI0_2
	adrp	x19, .LCPI0_31
	ldr	x10, [sp, #1688]
	ldr	x11, [sp, #1680]
	ldr	x12, [sp, #1656]
	str	q0, [sp, #672]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_1]
	adrp	x17, .LCPI0_3
	ldr	x13, [sp, #1648]
	mov	x15, xzr
	mov	x9, xzr
	str	q0, [sp, #656]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_2]
	adrp	x16, .LCPI0_5
	mov	x14, #-1                        // =0xffffffffffffffff
	str	q0, [sp, #640]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_3]
	adrp	x17, .LCPI0_6
	str	q0, [sp, #624]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_4]
	adrp	x18, .LCPI0_7
	str	q0, [sp, #608]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_5]
	adrp	x16, .LCPI0_8
	str	q0, [sp, #592]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_6]
	adrp	x17, .LCPI0_9
	str	q0, [sp, #576]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_7]
	adrp	x18, .LCPI0_10
	str	q0, [sp, #720]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_8]
	adrp	x16, .LCPI0_11
	str	q0, [sp, #560]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_9]
	adrp	x17, .LCPI0_12
	str	q0, [sp, #544]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_10]
	adrp	x18, .LCPI0_13
	str	q0, [sp, #528]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_11]
	adrp	x16, .LCPI0_14
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_12]
	adrp	x17, .LCPI0_15
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_13]
	adrp	x18, .LCPI0_16
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_14]
	adrp	x16, .LCPI0_17
	str	q0, [sp, #464]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_15]
	adrp	x17, .LCPI0_18
	str	q0, [sp, #704]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_16]
	adrp	x18, .LCPI0_19
	str	q0, [sp, #448]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_17]
	adrp	x16, .LCPI0_20
	str	q0, [sp, #432]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_18]
	adrp	x17, .LCPI0_21
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_19]
	adrp	x18, .LCPI0_22
	str	q0, [sp, #400]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_20]
	adrp	x16, .LCPI0_23
	str	q0, [sp, #384]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_21]
	adrp	x17, .LCPI0_24
	str	q0, [sp, #368]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_22]
	adrp	x18, .LCPI0_25
	str	q0, [sp, #352]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_23]
	adrp	x16, .LCPI0_26
	str	q0, [sp, #336]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_24]
	adrp	x17, .LCPI0_27
	str	q0, [sp, #320]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_25]
	adrp	x18, .LCPI0_28
	str	q0, [sp, #304]                  // 16-byte Folded Spill
	ldr	q0, [x16, :lo12:.LCPI0_26]
	mov	w16, #1                         // =0x1
	str	q0, [sp, #288]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_27]
	adrp	x17, .LCPI0_29
	str	q0, [sp, #272]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_28]
	adrp	x18, .LCPI0_30
	str	q0, [sp, #256]                  // 16-byte Folded Spill
	ldr	q0, [x17, :lo12:.LCPI0_29]
	add	x17, sp, #992
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	ldr	q0, [x18, :lo12:.LCPI0_30]
	add	x18, sp, #1248
	str	q0, [sp, #224]                  // 16-byte Folded Spill
	ldr	q0, [x19, :lo12:.LCPI0_31]
	add	x19, sp, #736
	str	q0, [sp, #208]                  // 16-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	lsl	x22, x15, #2
	sub	x26, x8, x15
	mov	x20, xzr
	lsl	x27, x14, x26
	cmp	x26, #63
	add	x21, x2, x22
	add	x24, x0, x22
	add	x23, x4, x22
	ldp	q2, q1, [x21, #224]
	csinv	x26, x14, x27, gt
	ldp	q5, q4, [x24, #224]
	ldp	q7, q6, [x24, #192]
	ldp	q17, q16, [x21, #160]
	add	v1.4s, v1.4s, v4.4s
	add	v2.4s, v2.4s, v5.4s
	ldp	q5, q4, [x21, #192]
	ldp	q19, q18, [x24, #160]
	ldp	q24, q23, [x21, #64]
	add	v4.4s, v4.4s, v6.4s
	ldp	q20, q6, [x23, #224]
	add	v7.4s, v5.4s, v7.4s
	add	v16.4s, v16.4s, v18.4s
	add	v17.4s, v17.4s, v19.4s
	ldp	q19, q18, [x23, #160]
	add	v1.4s, v6.4s, v1.4s
	add	v3.4s, v20.4s, v2.4s
	ldp	q6, q2, [x23, #192]
	ldp	q26, q25, [x24, #64]
	add	v0.4s, v2.4s, v4.4s
	add	v4.4s, v6.4s, v7.4s
	add	v6.4s, v18.4s, v16.4s
	add	v2.4s, v19.4s, v17.4s
	ldp	q18, q21, [x21]
	ldp	q19, q20, [x24]
	add	v23.4s, v23.4s, v25.4s
	ldp	q16, q7, [x21, #128]
	add	v20.4s, v21.4s, v20.4s
	ldp	q22, q21, [x24, #128]
	add	v18.4s, v18.4s, v19.4s
	ldp	q19, q27, [x23]
	stp	q2, q3, [sp, #176]              // 32-byte Folded Spill
	movi	v2.4s, #10
	add	v7.4s, v7.4s, v21.4s
	add	v16.4s, v16.4s, v22.4s
	add	v21.4s, v24.4s, v26.4s
	add	v22.4s, v27.4s, v20.4s
	ldp	q26, q24, [x21, #32]
	ldp	q28, q27, [x24, #32]
	add	v30.4s, v19.4s, v18.4s
	ldp	q31, q20, [x24, #96]
	smin	v5.4s, v4.4s, v2.4s
	ldp	q19, q29, [x21, #96]
	add	x21, x6, x22
	add	v26.4s, v26.4s, v28.4s
	add	v24.4s, v24.4s, v27.4s
	add	x22, x13, x22
	smin	v27.4s, v30.4s, v2.4s
	ldp	q10, q12, [x22, #32]
	add	v19.4s, v19.4s, v31.4s
	ldp	q31, q25, [x23, #32]
	add	v18.4s, v29.4s, v20.4s
	smin	v29.4s, v22.4s, v2.4s
	ldp	q20, q28, [x23, #64]
	add	v22.4s, v31.4s, v26.4s
	ldp	q8, q31, [x23, #96]
	ldp	q30, q26, [x23, #128]
	add	v20.4s, v20.4s, v21.4s
	add	v21.4s, v25.4s, v24.4s
	add	v23.4s, v28.4s, v23.4s
	add	v18.4s, v31.4s, v18.4s
	ldp	q25, q24, [x21]
	add	v16.4s, v30.4s, v16.4s
	smin	v30.4s, v22.4s, v2.4s
	add	v7.4s, v26.4s, v7.4s
	add	v19.4s, v8.4s, v19.4s
	cmgt	v28.4s, v27.4s, v25.4s
	cmgt	v9.4s, v29.4s, v24.4s
	smin	v31.4s, v21.4s, v2.4s
	smin	v3.4s, v18.4s, v2.4s
	smin	v21.4s, v20.4s, v2.4s
	smin	v25.4s, v1.4s, v2.4s
	smin	v20.4s, v16.4s, v2.4s
	smin	v15.4s, v7.4s, v2.4s
	smin	v23.4s, v23.4s, v2.4s
	ushll2	v22.2d, v28.4s, #0
	ushll2	v26.2d, v9.4s, #0
	ushll	v28.2d, v28.2s, #0
	ushll	v8.2d, v9.2s, #0
	smin	v17.4s, v19.4s, v2.4s
	smin	v19.4s, v6.4s, v2.4s
	str	q3, [sp, #688]                  // 16-byte Folded Spill
	ldr	q3, [sp, #656]                  // 16-byte Folded Reload
	stp	q23, q20, [sp, #48]             // 32-byte Folded Spill
	and	v18.16b, v22.16b, v3.16b
	mov	v16.16b, v3.16b
	ldr	q3, [sp, #624]                  // 16-byte Folded Reload
	stp	q17, q19, [sp, #16]             // 32-byte Folded Spill
	and	v22.16b, v26.16b, v3.16b
	mov	v7.16b, v3.16b
	ldr	q3, [sp, #672]                  // 16-byte Folded Reload
	stp	q15, q5, [sp, #80]              // 32-byte Folded Spill
	and	v26.16b, v28.16b, v3.16b
	mov	v14.16b, v3.16b
	ldr	q3, [sp, #640]                  // 16-byte Folded Reload
	and	v28.16b, v8.16b, v3.16b
	mov	v6.16b, v3.16b
	smin	v3.4s, v0.4s, v2.4s
	ldp	q9, q8, [x21, #32]
	orr	v0.16b, v22.16b, v18.16b
	ldp	q18, q22, [sp, #464]            // 32-byte Folded Reload
	str	q0, [sp, #160]                  // 16-byte Folded Spill
	orr	v0.16b, v28.16b, v26.16b
	cmgt	v28.4s, v30.4s, v9.4s
	ldp	q9, q1, [x22]
	cmgt	v26.4s, v31.4s, v8.4s
	ldp	q8, q13, [x22, #128]
	cmgt	v31.4s, v31.4s, v12.4s
	str	q0, [sp, #112]                  // 16-byte Folded Spill
	ldp	q11, q0, [x22, #192]
	cmgt	v29.4s, v29.4s, v1.4s
	cmgt	v9.4s, v27.4s, v9.4s
	cmgt	v30.4s, v30.4s, v10.4s
	stp	q3, q25, [sp, #128]             // 32-byte Folded Spill
	cmgt	v1.4s, v15.4s, v13.4s
	cmgt	v8.4s, v20.4s, v8.4s
	cmgt	v24.4s, v3.4s, v0.4s
	ushll2	v3.2d, v31.4s, #0
	cmgt	v27.4s, v5.4s, v11.4s
	ushll2	v12.2d, v29.4s, #0
	ushll2	v13.2d, v9.4s, #0
	ushll2	v0.2d, v30.4s, #0
	ushll	v9.2d, v9.2s, #0
	ldr	q5, [sp, #720]                  // 16-byte Folded Reload
	ushll	v29.2d, v29.2s, #0
	ldp	q10, q11, [x22, #64]
	ushll	v31.2d, v31.2s, #0
	and	v12.16b, v12.16b, v7.16b
	ldp	q7, q4, [sp, #592]              // 32-byte Folded Reload
	and	v13.16b, v13.16b, v16.16b
	and	v3.16b, v3.16b, v5.16b
	and	v9.16b, v9.16b, v14.16b
	ldp	q15, q14, [x22, #96]
	ldr	q5, [sp, #688]                  // 16-byte Folded Reload
	and	v0.16b, v0.16b, v4.16b
	ushll	v30.2d, v30.2s, #0
	cmgt	v10.4s, v21.4s, v10.4s
	orr	v12.16b, v12.16b, v13.16b
	and	v29.16b, v29.16b, v6.16b
	ldr	q16, [sp, #576]                 // 16-byte Folded Reload
	cmgt	v14.4s, v5.4s, v14.4s
	cmgt	v11.4s, v23.4s, v11.4s
	cmgt	v15.4s, v17.4s, v15.4s
	orr	v0.16b, v3.16b, v0.16b
	sshll	v3.2d, v8.2s, #0
	sshll2	v8.2d, v8.4s, #0
	and	v31.16b, v31.16b, v16.16b
	and	v30.16b, v30.16b, v7.16b
	orr	v9.16b, v29.16b, v9.16b
	ushll	v29.2d, v10.2s, #0
	ldp	q5, q6, [sp, #528]              // 32-byte Folded Reload
	orr	v23.16b, v0.16b, v12.16b
	ldr	q0, [sp, #448]                  // 16-byte Folded Reload
	ushll2	v12.2d, v14.4s, #0
	ushll	v13.2d, v11.2s, #0
	ushll2	v11.2d, v11.4s, #0
	ushll2	v10.2d, v10.4s, #0
	and	v8.16b, v8.16b, v0.16b
	ldr	q0, [sp, #704]                  // 16-byte Folded Reload
	orr	v30.16b, v31.16b, v30.16b
	ushll	v31.2d, v15.2s, #0
	ushll2	v15.2d, v15.4s, #0
	and	v29.16b, v29.16b, v6.16b
	ldr	q6, [sp, #560]                  // 16-byte Folded Reload
	and	v12.16b, v12.16b, v0.16b
	ldp	q0, q20, [sp, #496]             // 32-byte Folded Reload
	and	v13.16b, v13.16b, v5.16b
	ushll	v14.2d, v14.2s, #0
	and	v11.16b, v11.16b, v20.16b
	and	v10.16b, v10.16b, v6.16b
	orr	v30.16b, v30.16b, v9.16b
	and	v15.16b, v15.16b, v0.16b
	ldp	q6, q0, [sp, #416]              // 32-byte Folded Reload
	orr	v29.16b, v13.16b, v29.16b
	sshll2	v13.2d, v1.4s, #0
	and	v31.16b, v31.16b, v22.16b
	orr	v9.16b, v11.16b, v10.16b
	ldp	q10, q11, [x22, #160]
	and	v3.16b, v3.16b, v0.16b
	sshll	v0.2d, v1.2s, #0
	ldr	q1, [sp, #400]                  // 16-byte Folded Reload
	orr	v8.16b, v8.16b, v12.16b
	and	v14.16b, v14.16b, v18.16b
	orr	v29.16b, v31.16b, v29.16b
	and	v13.16b, v13.16b, v1.16b
	cmgt	v11.4s, v19.4s, v11.4s
	sshll2	v31.2d, v27.4s, #0
	and	v0.16b, v0.16b, v6.16b
	ldr	q6, [sp, #320]                  // 16-byte Folded Reload
	orr	v9.16b, v15.16b, v9.16b
	orr	v3.16b, v3.16b, v14.16b
	sshll2	v17.2d, v24.4s, #0
	orr	v8.16b, v13.16b, v8.16b
	ldp	q1, q13, [sp, #176]             // 32-byte Folded Reload
	sshll2	v12.2d, v11.4s, #0
	ldp	q14, q15, [x22, #224]
	smin	v1.4s, v1.4s, v2.4s
	and	v31.16b, v31.16b, v6.16b
	ldr	q6, [sp, #336]                  // 16-byte Folded Reload
	smin	v19.4s, v13.4s, v2.4s
	ldr	q2, [sp, #272]                  // 16-byte Folded Reload
	sshll	v27.2d, v27.2s, #0
	sshll	v11.2d, v11.2s, #0
	cmgt	v15.4s, v25.4s, v15.4s
	and	v12.16b, v12.16b, v6.16b
	orr	v0.16b, v0.16b, v3.16b
	and	v13.16b, v17.16b, v2.16b
	ldr	q2, [sp, #304]                  // 16-byte Folded Reload
	ushll	v3.2d, v28.2s, #0
	ushll2	v28.2d, v28.4s, #0
	cmgt	v14.4s, v19.4s, v14.4s
	cmgt	v10.4s, v1.4s, v10.4s
	and	v27.16b, v27.16b, v2.16b
	ldp	q2, q6, [sp, #352]              // 32-byte Folded Reload
	orr	v31.16b, v31.16b, v12.16b
	sshll	v12.2d, v15.2s, #0
	and	v3.16b, v3.16b, v7.16b
	and	v11.16b, v11.16b, v2.16b
	ldr	q2, [sp, #224]                  // 16-byte Folded Reload
	and	v17.16b, v28.16b, v4.16b
	sshll	v4.2d, v24.2s, #0
	sshll2	v28.2d, v15.4s, #0
	orr	v31.16b, v13.16b, v31.16b
	and	v12.16b, v12.16b, v2.16b
	ldr	q2, [sp, #288]                  // 16-byte Folded Reload
	sshll2	v13.2d, v14.4s, #0
	orr	v27.16b, v27.16b, v11.16b
	sshll	v11.2d, v10.2s, #0
	sshll2	v10.2d, v10.4s, #0
	and	v4.16b, v4.16b, v2.16b
	ldr	q2, [sp, #208]                  // 16-byte Folded Reload
	sshll	v14.2d, v14.2s, #0
	ldr	q7, [sp, #48]                   // 16-byte Folded Reload
	lsl	x22, x9, #3
	str	q19, [sp, #192]                 // 16-byte Folded Spill
	and	v28.16b, v28.16b, v2.16b
	ldr	q2, [sp, #256]                  // 16-byte Folded Reload
	and	v11.16b, v11.16b, v6.16b
	orr	v4.16b, v4.16b, v27.16b
	orr	v27.16b, v29.16b, v30.16b
	ldr	x24, [x5, x22]
	and	v13.16b, v13.16b, v2.16b
	ldr	q2, [sp, #384]                  // 16-byte Folded Reload
	ldr	x25, [x3, x22]
	orr	v0.16b, v11.16b, v0.16b
	ldp	q30, q29, [x21, #64]
	and	v10.16b, v10.16b, v2.16b
	ldr	q2, [sp, #240]                  // 16-byte Folded Reload
	ldr	x23, [x1, x22]
	orr	v31.16b, v13.16b, v31.16b
	ldp	q15, q13, [sp, #432]            // 32-byte Folded Reload
	and	v14.16b, v14.16b, v2.16b
	orr	v2.16b, v9.16b, v23.16b
	orr	v0.16b, v0.16b, v27.16b
	orr	v8.16b, v10.16b, v8.16b
	ushll	v9.2d, v26.2s, #0
	ushll2	v26.2d, v26.4s, #0
	orr	v27.16b, v28.16b, v31.16b
	cmgt	v25.4s, v21.4s, v30.4s
	cmgt	v28.4s, v7.4s, v29.4s
	orr	v4.16b, v14.16b, v4.16b
	ldp	q30, q29, [x21, #96]
	orr	v2.16b, v8.16b, v2.16b
	and	v31.16b, v9.16b, v16.16b
	and	x24, x25, x24
	ushll	v8.2d, v25.2s, #0
	ushll2	v9.2d, v25.4s, #0
	and	x26, x23, x26
	orr	v4.16b, v12.16b, v4.16b
	ldp	q12, q7, [sp, #544]             // 32-byte Folded Reload
	orr	v27.16b, v27.16b, v2.16b
	ldp	q24, q2, [x21, #192]
	orr	v3.16b, v31.16b, v3.16b
	ldr	x23, [x12, x22]
	and	x24, x26, x24
	orr	v0.16b, v4.16b, v0.16b
	ushll	v4.2d, v28.2s, #0
	ushll2	v28.2d, v28.4s, #0
	str	q2, [sp]                        // 16-byte Folded Spill
	ldr	q2, [sp, #720]                  // 16-byte Folded Reload
	and	v31.16b, v9.16b, v7.16b
	ldr	x22, [x7, x22]
	and	v26.16b, v26.16b, v2.16b
	ldr	q2, [sp, #16]                   // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v27.16b
	and	v27.16b, v8.16b, v12.16b
	ldp	q10, q8, [x21, #128]
	cmgt	v23.4s, v2.4s, v30.4s
	ldr	q2, [sp, #688]                  // 16-byte Folded Reload
	and	v4.16b, v4.16b, v5.16b
	and	v28.16b, v28.16b, v20.16b
	ldp	q30, q25, [x21, #160]
	cmgt	v21.4s, v2.4s, v29.4s
	ext	v29.16b, v0.16b, v0.16b, #8
	ldp	q5, q2, [sp, #64]               // 32-byte Folded Reload
	ushll	v11.2d, v23.2s, #0
	ushll2	v23.2d, v23.4s, #0
	orr	v4.16b, v4.16b, v27.16b
	cmgt	v20.4s, v5.4s, v10.4s
	orr	v17.16b, v26.16b, v17.16b
	orr	v26.16b, v28.16b, v31.16b
	ldr	q5, [sp, #112]                  // 16-byte Folded Reload
	movi	v31.4s, #2
	and	v27.16b, v11.16b, v22.16b
	ldr	q11, [sp, #496]                 // 16-byte Folded Reload
	orr	v0.8b, v0.8b, v29.8b
	ushll	v22.2d, v21.2s, #0
	ushll2	v21.2d, v21.4s, #0
	cmgt	v19.4s, v2.4s, v8.4s
	and	v28.16b, v23.16b, v11.16b
	sshll	v23.2d, v20.2s, #0
	sshll2	v20.2d, v20.4s, #0
	fmov	x25, d0
	ldr	q0, [sp, #704]                  // 16-byte Folded Reload
	orr	v3.16b, v3.16b, v5.16b
	orr	v4.16b, v27.16b, v4.16b
	and	v22.16b, v22.16b, v18.16b
	cmgt	v2.4s, v1.4s, v30.4s
	and	v0.16b, v21.16b, v0.16b
	and	v21.16b, v23.16b, v15.16b
	ldr	q5, [sp, #160]                  // 16-byte Folded Reload
	and	x25, x24, x25
	sshll	v27.2d, v19.2s, #0
	and	v1.16b, v20.16b, v13.16b
	and	x25, x25, x23
	sshll2	v19.2d, v19.4s, #0
	str	q2, [sp, #48]                   // 16-byte Folded Spill
	ldp	q23, q14, [sp, #400]            // 32-byte Folded Reload
	dup	v20.2d, x25
	orr	v18.16b, v17.16b, v5.16b
	orr	v3.16b, v4.16b, v3.16b
	orr	v4.16b, v21.16b, v22.16b
	sshll	v22.2d, v2.2s, #0
	ldp	q5, q2, [sp, #656]              // 32-byte Folded Reload
	and	v21.16b, v27.16b, v14.16b
	orr	v0.16b, v1.16b, v0.16b
	and	v1.16b, v19.16b, v23.16b
	str	q3, [sp, #688]                  // 16-byte Folded Spill
	orr	v3.16b, v28.16b, v26.16b
	and	v8.16b, v20.16b, v12.16b
	and	v19.16b, v20.16b, v5.16b
	and	v26.16b, v20.16b, v2.16b
	and	v22.16b, v22.16b, v6.16b
	ldp	q2, q5, [sp, #624]              // 32-byte Folded Reload
	orr	v4.16b, v21.16b, v4.16b
	orr	v0.16b, v1.16b, v0.16b
	and	v9.16b, v20.16b, v7.16b
	and	v12.16b, v20.16b, v23.16b
	and	v28.16b, v20.16b, v2.16b
	ldr	q2, [sp, #32]                   // 16-byte Folded Reload
	and	v27.16b, v20.16b, v5.16b
	str	q0, [sp, #112]                  // 16-byte Folded Spill
	orr	v0.16b, v22.16b, v4.16b
	cmgt	v25.4s, v2.4s, v25.4s
	orr	v2.16b, v3.16b, v18.16b
	ldr	q3, [sp, #96]                   // 16-byte Folded Reload
	cmeq	v18.2d, v19.2d, #0
	cmeq	v19.2d, v26.2d, #0
	cmeq	v26.2d, v27.2d, #0
	cmgt	v3.4s, v3.4s, v24.4s
	cmeq	v24.2d, v28.2d, #0
	stp	q0, q2, [sp, #160]              // 32-byte Folded Spill
	ldp	q2, q5, [sp, #592]              // 32-byte Folded Reload
	sshll2	v0.2d, v25.4s, #0
	sshll	v1.2d, v25.2s, #0
	uzp1	v21.4s, v19.4s, v18.4s
	uzp1	v16.4s, v26.4s, v24.4s
	sshll	v4.2d, v3.2s, #0
	sshll2	v3.2d, v3.4s, #0
	and	v24.16b, v20.16b, v2.16b
	ldr	q2, [sp, #576]                  // 16-byte Folded Reload
	and	v22.16b, v20.16b, v5.16b
	ldp	q17, q19, [sp, #336]            // 32-byte Folded Reload
	ldr	q5, [sp, #128]                  // 16-byte Folded Reload
	and	v25.16b, v20.16b, v2.16b
	ldr	q2, [sp, #720]                  // 16-byte Folded Reload
	mvn	v28.16b, v21.16b
	ldp	q18, q26, [sp, #304]            // 32-byte Folded Reload
	cmeq	v6.2d, v24.2d, #0
	and	v27.16b, v20.16b, v2.16b
	ldr	q2, [sp]                        // 16-byte Folded Reload
	and	v1.16b, v1.16b, v19.16b
	cmeq	v25.2d, v25.2d, #0
	and	v0.16b, v0.16b, v17.16b
	and	v29.16b, v16.16b, v31.16b
	cmgt	v5.4s, v5.4s, v2.4s
	cmeq	v2.2d, v22.2d, #0
	and	v4.16b, v4.16b, v18.16b
	cmeq	v24.2d, v27.2d, #0
	and	v3.16b, v3.16b, v26.16b
	and	v27.16b, v21.16b, v31.16b
	mvn	v30.16b, v16.16b
	stp	q21, q16, [sp, #80]             // 32-byte Folded Spill
	uzp1	v7.4s, v6.4s, v2.4s
	orr	v21.16b, v4.16b, v1.16b
	cmeq	v1.2d, v9.2d, #0
	uzp1	v6.4s, v25.4s, v24.4s
	cmeq	v4.2d, v8.2d, #0
	sshll2	v10.2d, v5.4s, #0
	ldp	q16, q25, [sp, #512]            // 32-byte Folded Reload
	mov	v22.16b, v5.16b
	orr	v5.16b, v3.16b, v0.16b
	sub	v0.4s, v27.4s, v28.4s
	sub	v3.4s, v29.4s, v30.4s
	and	v27.16b, v7.16b, v31.16b
	mvn	v28.16b, v7.16b
	ldr	q2, [sp, #272]                  // 16-byte Folded Reload
	str	q6, [sp, #128]                  // 16-byte Folded Spill
	and	v24.16b, v20.16b, v25.16b
	and	v25.16b, v20.16b, v16.16b
	and	v29.16b, v6.16b, v31.16b
	mvn	v30.16b, v6.16b
	uzp1	v6.4s, v4.4s, v1.4s
	ldr	q1, [sp, #480]                  // 16-byte Folded Reload
	str	q0, [sp, #1248]
	sub	v27.4s, v27.4s, v28.4s
	str	q3, [sp, #1264]
	cmeq	v0.2d, v25.2d, #0
	cmeq	v3.2d, v24.2d, #0
	and	v4.16b, v20.16b, v1.16b
	ldr	q1, [sp, #704]                  // 16-byte Folded Reload
	and	v25.16b, v20.16b, v11.16b
	sub	v28.4s, v29.4s, v30.4s
	and	v8.16b, v10.16b, v2.16b
	and	v30.16b, v6.16b, v31.16b
	and	v9.16b, v20.16b, v1.16b
	ldr	q1, [sp, #464]                  // 16-byte Folded Reload
	uzp1	v24.4s, v3.4s, v0.4s
	cmeq	v0.2d, v25.2d, #0
	cmeq	v3.2d, v4.2d, #0
	mvn	v10.16b, v6.16b
	and	v29.16b, v20.16b, v1.16b
	and	v11.16b, v20.16b, v14.16b
	str	q27, [sp, #1280]
	cmeq	v4.2d, v9.2d, #0
	and	v9.16b, v20.16b, v13.16b
	str	q28, [sp, #1296]
	uzp1	v27.4s, v3.4s, v0.4s
	ldp	q1, q16, [sp, #368]             // 32-byte Folded Reload
	cmeq	v25.2d, v29.2d, #0
	and	v29.16b, v20.16b, v15.16b
	sub	v10.4s, v30.4s, v10.4s
	cmeq	v0.2d, v9.2d, #0
	cmeq	v30.2d, v11.2d, #0
	mvn	v9.16b, v24.16b
	and	v11.16b, v20.16b, v1.16b
	ldr	q1, [sp, #48]                   // 16-byte Folded Reload
	str	q7, [sp, #64]                   // 16-byte Folded Spill
	uzp1	v25.4s, v25.4s, v4.4s
	cmeq	v3.2d, v29.2d, #0
	cmeq	v29.2d, v12.2d, #0
	and	v4.16b, v24.16b, v31.16b
	and	v12.16b, v20.16b, v16.16b
	and	v13.16b, v27.16b, v31.16b
	mvn	v14.16b, v27.16b
	str	q10, [sp, #1312]
	sshll2	v15.2d, v1.4s, #0
	uzp1	v28.4s, v3.4s, v0.4s
	uzp1	v29.4s, v30.4s, v29.4s
	ldr	q1, [sp, #192]                  // 16-byte Folded Reload
	and	v0.16b, v25.16b, v31.16b
	mvn	v3.16b, v25.16b
	sub	v4.4s, v4.4s, v9.4s
	cmeq	v30.2d, v12.2d, #0
	cmeq	v9.2d, v11.2d, #0
	sub	v11.4s, v13.4s, v14.4s
	and	v12.16b, v20.16b, v19.16b
	and	v13.16b, v20.16b, v17.16b
	orr	v17.16b, v8.16b, v5.16b
	sub	v0.4s, v0.4s, v3.4s
	and	v3.16b, v28.16b, v31.16b
	mvn	v14.16b, v28.16b
	uzp1	v30.4s, v9.4s, v30.4s
	and	v9.16b, v29.16b, v31.16b
	mvn	v10.16b, v29.16b
	cmeq	v13.2d, v13.2d, #0
	cmeq	v12.2d, v12.2d, #0
	str	q4, [sp, #1328]
	sub	v3.4s, v3.4s, v14.4s
	ldp	q4, q8, [x21, #224]
	sub	v9.4s, v9.4s, v10.4s
	str	q11, [sp, #1344]
	and	v10.16b, v20.16b, v18.16b
	uzp1	v23.4s, v12.4s, v13.4s
	str	q0, [sp, #1360]
	and	v0.16b, v30.16b, v31.16b
	mvn	v5.16b, v30.16b
	and	v11.16b, v20.16b, v26.16b
	cmgt	v19.4s, v1.4s, v4.4s
	str	q3, [sp, #1376]
	ldr	q1, [sp, #288]                  // 16-byte Folded Reload
	and	v13.16b, v20.16b, v2.16b
	str	q9, [sp, #1392]
	cmeq	v10.2d, v10.2d, #0
	sshll	v26.2d, v22.2s, #0
	and	v3.16b, v23.16b, v31.16b
	mvn	v9.16b, v23.16b
	str	q6, [sp, #32]                   // 16-byte Folded Spill
	and	v12.16b, v20.16b, v1.16b
	cmeq	v11.2d, v11.2d, #0
	sub	v6.4s, v0.4s, v5.4s
	ldp	q7, q0, [sp, #240]              // 32-byte Folded Reload
	cmeq	v13.2d, v13.2d, #0
	sub	v3.4s, v3.4s, v9.4s
	ldp	q2, q4, [sp, #208]              // 32-byte Folded Reload
	cmeq	v12.2d, v12.2d, #0
	uzp1	v22.4s, v10.4s, v11.4s
	and	v5.16b, v26.16b, v1.16b
	and	v9.16b, v20.16b, v7.16b
	and	v14.16b, v20.16b, v0.16b
	sshll2	v1.2d, v19.4s, #0
	and	v10.16b, v20.16b, v4.16b
	and	v11.16b, v20.16b, v2.16b
	and	v15.16b, v15.16b, v16.16b
	str	q3, [sp, #1424]
	ldr	q3, [sp, #144]                  // 16-byte Folded Reload
	uzp1	v20.4s, v12.4s, v13.4s
	sshll	v12.2d, v19.2s, #0
	cmeq	v26.2d, v14.2d, #0
	cmeq	v9.2d, v9.2d, #0
	cmeq	v11.2d, v11.2d, #0
	cmeq	v10.2d, v10.2d, #0
	cmgt	v3.4s, v3.4s, v8.4s
	orr	v5.16b, v5.16b, v21.16b
	and	v1.16b, v1.16b, v0.16b
	ldr	q0, [sp, #112]                  // 16-byte Folded Reload
	uzp1	v19.4s, v9.4s, v26.4s
	and	v7.16b, v12.16b, v7.16b
	str	q6, [sp, #1408]
	uzp1	v26.4s, v10.4s, v11.4s
	sshll2	v10.2d, v3.4s, #0
	sshll	v3.2d, v3.2s, #0
	orr	v21.16b, v15.16b, v0.16b
	orr	v1.16b, v1.16b, v17.16b
	and	v8.16b, v22.16b, v31.16b
	orr	v0.16b, v7.16b, v5.16b
	mvn	v13.16b, v22.16b
	and	v9.16b, v20.16b, v31.16b
	and	v7.16b, v10.16b, v2.16b
	and	v3.16b, v3.16b, v4.16b
	mvn	v14.16b, v20.16b
	ldp	q4, q2, [sp, #160]              // 32-byte Folded Reload
	and	v11.16b, v19.16b, v31.16b
	sub	v8.4s, v8.4s, v13.4s
	mvn	v12.16b, v19.16b
	and	v13.16b, v26.16b, v31.16b
	orr	v1.16b, v7.16b, v1.16b
	orr	v0.16b, v3.16b, v0.16b
	sub	v9.4s, v9.4s, v14.4s
	orr	v17.16b, v21.16b, v2.16b
	ldr	q2, [sp, #80]                   // 16-byte Folded Reload
	movi	v21.4s, #3
	mvn	v14.16b, v26.16b
	sub	v10.4s, v11.4s, v12.4s
	mov	v7.16b, v2.16b
	ldr	q2, [sp, #688]                  // 16-byte Folded Reload
	str	q8, [sp, #1440]
	orr	v1.16b, v1.16b, v17.16b
	str	q9, [sp, #1456]
	orr	v16.16b, v4.16b, v2.16b
	ldr	q2, [sp, #96]                   // 16-byte Folded Reload
	mov	v4.16b, v19.16b
	bsl	v7.16b, v21.16b, v31.16b
	sub	v8.4s, v13.4s, v14.4s
	str	q10, [sp, #1472]
	mov	v3.16b, v2.16b
	ldr	q2, [sp, #64]                   // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v16.16b
	bsl	v4.16b, v21.16b, v31.16b
	mov	v18.16b, v2.16b
	ldr	q2, [sp, #128]                  // 16-byte Folded Reload
	bsl	v3.16b, v21.16b, v31.16b
	str	q8, [sp, #1488]
	orr	v0.16b, v0.16b, v1.16b
	mov	v1.16b, v25.16b
	mov	v6.16b, v2.16b
	ldr	q2, [sp, #32]                   // 16-byte Folded Reload
	bsl	v18.16b, v21.16b, v31.16b
	str	q4, [sp, #1216]
	stp	q7, q3, [sp, #992]
	mov	v3.16b, v24.16b
	bsl	v2.16b, v21.16b, v31.16b
	bsl	v1.16b, v21.16b, v31.16b
	bsl	v6.16b, v21.16b, v31.16b
	mov	v7.16b, v27.16b
	str	q18, [sp, #1024]
	bsl	v3.16b, v21.16b, v31.16b
	str	q2, [sp, #1056]
	mov	v2.16b, v28.16b
	bsl	v7.16b, v21.16b, v31.16b
	str	q1, [sp, #1104]
	mov	v1.16b, v23.16b
	str	q6, [sp, #1040]
	ext	v6.16b, v0.16b, v0.16b, #8
	str	q3, [sp, #1072]
	mov	v3.16b, v29.16b
	bsl	v2.16b, v21.16b, v31.16b
	bsl	v1.16b, v21.16b, v31.16b
	str	q7, [sp, #1088]
	mov	v7.16b, v30.16b
	bsl	v3.16b, v21.16b, v31.16b
	orr	v0.8b, v0.8b, v6.8b
	str	q2, [sp, #1120]
	mov	v2.16b, v22.16b
	bsl	v7.16b, v21.16b, v31.16b
	str	q1, [sp, #1168]
	mov	v1.16b, v26.16b
	fmov	x21, d0
	str	q3, [sp, #1136]
	mov	v3.16b, v20.16b
	bsl	v2.16b, v21.16b, v31.16b
	bsl	v1.16b, v21.16b, v31.16b
	str	q7, [sp, #1152]
	and	x25, x21, x24
	and	x21, x22, x24
	bsl	v3.16b, v21.16b, v31.16b
	and	x22, x25, x22
	str	q2, [sp, #1184]
	str	q1, [sp, #1232]
	str	q3, [sp, #1200]
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x24, x16, x20
	tst	x24, x22
	lsl	x24, x20, #2
	add	x20, x20, #1
	csel	x25, x17, x18, eq
	cmp	x20, #64
	ldr	w25, [x25, x24]
	str	w25, [x19, x24]
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q0, q1, [sp, #736]
	add	x20, x10, x15, lsl #2
	and	x15, x21, x23
	str	x15, [x11, x9, lsl #3]
	add	x9, x9, #1
	lsl	x15, x9, #6
	stp	q0, q1, [x20]
	ldp	q2, q0, [sp, #768]
	cmp	x15, x8
	stp	q2, q0, [x20, #32]
	ldp	q1, q0, [sp, #800]
	stp	q1, q0, [x20, #64]
	ldp	q2, q0, [sp, #832]
	stp	q2, q0, [x20, #96]
	ldp	q1, q0, [sp, #864]
	stp	q1, q0, [x20, #128]
	ldp	q2, q0, [sp, #896]
	stp	q2, q0, [x20, #160]
	ldp	q1, q0, [sp, #928]
	stp	q1, q0, [x20, #192]
	ldp	q2, q0, [sp, #960]
	stp	q2, q0, [x20, #224]
	b.lt	.LBB0_2
.LBB0_5:
	add	sp, sp, #1504
	ldp	x20, x19, [sp, #128]            // 16-byte Folded Reload
	ldp	x22, x21, [sp, #112]            // 16-byte Folded Reload
	ldp	x24, x23, [sp, #96]             // 16-byte Folded Reload
	ldp	x26, x25, [sp, #80]             // 16-byte Folded Reload
	ldp	x29, x27, [sp, #64]             // 16-byte Folded Reload
	ldp	d9, d8, [sp, #48]               // 16-byte Folded Reload
	ldp	d11, d10, [sp, #32]             // 16-byte Folded Reload
	ldp	d13, d12, [sp, #16]             // 16-byte Folded Reload
	ldp	d15, d14, [sp], #144            // 16-byte Folded Reload
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
