	.text
	.file	"is-a-fair-roll-k.c"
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
	subs	x9, x6, #1
	b.lt	.LBB0_4
// %bb.1:
	stp	d15, d14, [sp, #-80]!           // 16-byte Folded Spill
	stp	d13, d12, [sp, #16]             // 16-byte Folded Spill
	stp	d11, d10, [sp, #32]             // 16-byte Folded Spill
	stp	d9, d8, [sp, #48]               // 16-byte Folded Spill
	stp	x29, x19, [sp, #64]             // 16-byte Folded Spill
	sub	sp, sp, #784
	adrp	x10, .LCPI0_0
	adrp	x11, .LCPI0_1
	lsr	x9, x9, #6
	ldr	q0, [x10, :lo12:.LCPI0_0]
	adrp	x10, .LCPI0_2
	adrp	x12, .LCPI0_31
	ldr	x8, [sp, #864]
	add	x9, x9, #1
	mov	x13, #-1                        // =0xffffffffffffffff
	str	q0, [sp, #736]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_1]
	adrp	x11, .LCPI0_4
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_2]
	adrp	x10, .LCPI0_3
	str	q0, [sp, #304]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_3]
	adrp	x10, .LCPI0_5
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_4]
	adrp	x11, .LCPI0_7
	str	q0, [sp, #288]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_5]
	adrp	x10, .LCPI0_6
	str	q0, [sp, #272]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_6]
	adrp	x10, .LCPI0_8
	str	q0, [sp, #464]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_7]
	adrp	x11, .LCPI0_10
	str	q0, [sp, #720]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_8]
	adrp	x10, .LCPI0_9
	str	q0, [sp, #704]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_9]
	adrp	x10, .LCPI0_11
	str	q0, [sp, #448]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_10]
	adrp	x11, .LCPI0_13
	str	q0, [sp, #432]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_11]
	adrp	x10, .LCPI0_12
	str	q0, [sp, #768]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_12]
	adrp	x10, .LCPI0_14
	str	q0, [sp, #688]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_13]
	adrp	x11, .LCPI0_16
	str	q0, [sp, #672]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_14]
	adrp	x10, .LCPI0_15
	str	q0, [sp, #656]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_15]
	adrp	x10, .LCPI0_17
	str	q0, [sp, #640]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_16]
	adrp	x11, .LCPI0_19
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_17]
	adrp	x10, .LCPI0_18
	str	q0, [sp, #624]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_18]
	adrp	x10, .LCPI0_20
	str	q0, [sp, #608]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_19]
	adrp	x11, .LCPI0_22
	str	q0, [sp, #592]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_20]
	adrp	x10, .LCPI0_21
	str	q0, [sp, #752]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_21]
	adrp	x10, .LCPI0_23
	str	q0, [sp, #576]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_22]
	adrp	x11, .LCPI0_25
	str	q0, [sp, #400]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_23]
	adrp	x10, .LCPI0_24
	str	q0, [sp, #560]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_24]
	adrp	x10, .LCPI0_26
	str	q0, [sp, #544]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_25]
	adrp	x11, .LCPI0_28
	str	q0, [sp, #384]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_26]
	adrp	x10, .LCPI0_27
	str	q0, [sp, #528]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_27]
	adrp	x10, .LCPI0_29
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_28]
	adrp	x11, .LCPI0_30
	str	q0, [sp, #368]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_29]
	add	x10, x4, #128
	str	q0, [sp, #352]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_30]
	add	x11, x2, #128
	str	q0, [sp, #336]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_31]
	add	x12, x0, #128
	str	q0, [sp, #320]                  // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q17, q6, [x12, #-128]
	lsl	x18, x13, x6
	ldp	q16, q0, [x12, #-96]
	cmp	x6, #63
	ldur	q1, [x12, #-64]
	ldr	q4, [sp, #736]                  // 16-byte Folded Reload
	csinv	x18, x13, x18, gt
	cmgt	v3.4s, v6.4s, #0
	cmgt	v2.4s, v17.4s, #0
	cmgt	v19.4s, v0.4s, #0
	stp	q1, q0, [sp, #208]              // 32-byte Folded Spill
	ldur	q0, [x12, #-48]
	cmgt	v18.4s, v16.4s, #0
	cmgt	v22.4s, v1.4s, #0
	sub	x6, x6, #64
	ushll2	v21.2d, v3.4s, #0
	ushll	v3.2d, v3.2s, #0
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	cmgt	v23.4s, v0.4s, #0
	ldr	q0, [sp, #304]                  // 16-byte Folded Reload
	ushll	v20.2d, v2.2s, #0
	ushll2	v2.2d, v2.4s, #0
	ushll	v24.2d, v18.2s, #0
	ushll2	v18.2d, v18.4s, #0
	and	v3.16b, v3.16b, v0.16b
	ldp	q0, q5, [sp, #480]              // 32-byte Folded Reload
	ushll	v27.2d, v19.2s, #0
	and	v20.16b, v20.16b, v4.16b
	ushll2	v26.2d, v19.4s, #0
	ushll	v28.2d, v22.2s, #0
	and	v21.16b, v21.16b, v0.16b
	ldp	q0, q1, [sp, #272]              // 32-byte Folded Reload
	and	v2.16b, v2.16b, v5.16b
	ushll2	v22.2d, v22.4s, #0
	subs	x9, x9, #1
	orr	v25.16b, v3.16b, v20.16b
	ushll	v3.2d, v23.2s, #0
	and	v30.16b, v24.16b, v0.16b
	ldr	q0, [sp, #464]                  // 16-byte Folded Reload
	and	v29.16b, v18.16b, v1.16b
	orr	v24.16b, v21.16b, v2.16b
	ushll2	v2.2d, v23.4s, #0
	and	v23.16b, v27.16b, v0.16b
	ldp	q0, q1, [sp, #704]              // 32-byte Folded Reload
	ldp	q18, q19, [x12, #-32]
	ldr	x0, [x3], #8
	and	v26.16b, v26.16b, v1.16b
	and	v22.16b, v22.16b, v0.16b
	orr	v30.16b, v23.16b, v30.16b
	ldp	q0, q1, [sp, #432]              // 32-byte Folded Reload
	cmgt	v21.4s, v18.4s, #0
	ldr	x4, [x1], #8
	and	x0, x0, x18
	orr	v26.16b, v26.16b, v29.16b
	orr	v30.16b, v30.16b, v25.16b
	and	v3.16b, v3.16b, v0.16b
	ldr	q0, [sp, #768]                  // 16-byte Folded Reload
	and	v27.16b, v28.16b, v1.16b
	cmgt	v28.4s, v19.4s, #0
	ldp	q20, q1, [x12]
	and	v31.16b, v2.16b, v0.16b
	ushll2	v8.2d, v21.4s, #0
	ushll	v21.2d, v21.2s, #0
	ldp	q0, q2, [sp, #672]              // 32-byte Folded Reload
	orr	v27.16b, v3.16b, v27.16b
	cmgt	v29.4s, v20.4s, #0
	ushll	v23.2d, v28.2s, #0
	ushll2	v28.2d, v28.4s, #0
	cmgt	v12.4s, v1.4s, #0
	orr	v31.16b, v31.16b, v22.16b
	orr	v26.16b, v26.16b, v24.16b
	and	v8.16b, v8.16b, v2.16b
	and	v10.16b, v21.16b, v0.16b
	ldr	q21, [sp, #416]                 // 16-byte Folded Reload
	ldp	q0, q2, [sp, #640]              // 32-byte Folded Reload
	sshll	v9.2d, v29.2s, #0
	sshll2	v29.2d, v29.4s, #0
	sshll2	v24.2d, v12.4s, #0
	str	q1, [sp, #256]                  // 16-byte Folded Spill
	ldr	q1, [sp, #592]                  // 16-byte Folded Reload
	orr	v27.16b, v10.16b, v27.16b
	sshll	v10.2d, v12.2s, #0
	and	v11.16b, v23.16b, v2.16b
	ldp	q3, q23, [x12, #32]
	ldp	q22, q2, [x12, #64]
	and	v28.16b, v28.16b, v0.16b
	ldr	q0, [sp, #624]                  // 16-byte Folded Reload
	and	v29.16b, v29.16b, v21.16b
	orr	v31.16b, v8.16b, v31.16b
	cmgt	v15.4s, v23.4s, #0
	str	q3, [sp, #128]                  // 16-byte Folded Spill
	cmgt	v3.4s, v3.4s, #0
	and	v9.16b, v9.16b, v0.16b
	cmgt	v0.4s, v22.4s, #0
	str	q2, [sp, #160]                  // 16-byte Folded Spill
	orr	v28.16b, v29.16b, v28.16b
	cmgt	v12.4s, v2.4s, #0
	orr	v26.16b, v31.16b, v26.16b
	sshll2	v29.2d, v15.4s, #0
	ldp	q7, q2, [x12, #96]
	orr	v8.16b, v9.16b, v11.16b
	and	v11.16b, v24.16b, v1.16b
	ldr	q1, [sp, #560]                  // 16-byte Folded Reload
	sshll2	v9.2d, v0.4s, #0
	sshll	v15.2d, v15.2s, #0
	sshll	v0.2d, v0.2s, #0
	str	q7, [sp, #112]                  // 16-byte Folded Spill
	and	v29.16b, v29.16b, v1.16b
	ldr	q1, [sp, #544]                  // 16-byte Folded Reload
	cmgt	v14.4s, v7.4s, #0
	ldp	q25, q7, [sp, #384]             // 32-byte Folded Reload
	and	v9.16b, v9.16b, v1.16b
	ldr	q24, [sp, #608]                 // 16-byte Folded Reload
	orr	v28.16b, v11.16b, v28.16b
	sshll2	v13.2d, v12.4s, #0
	str	q2, [sp, #176]                  // 16-byte Folded Spill
	orr	v27.16b, v27.16b, v30.16b
	and	v11.16b, v15.16b, v7.16b
	sshll2	v15.2d, v3.4s, #0
	and	v10.16b, v10.16b, v24.16b
	ldr	q24, [sp, #752]                 // 16-byte Folded Reload
	and	v1.16b, v0.16b, v25.16b
	orr	v29.16b, v9.16b, v29.16b
	sshll	v9.2d, v12.2s, #0
	and	x18, x4, x18
	and	v15.16b, v15.16b, v24.16b
	ldp	q0, q24, [sp, #512]             // 32-byte Folded Reload
	orr	v31.16b, v10.16b, v8.16b
	and	v12.16b, v13.16b, v0.16b
	sshll2	v13.2d, v14.4s, #0
	cmgt	v0.4s, v2.4s, #0
	and	v9.16b, v9.16b, v24.16b
	ldp	q24, q30, [sp, #352]            // 32-byte Folded Reload
	sshll	v2.2d, v3.2s, #0
	sshll	v14.2d, v14.2s, #0
	ldr	q3, [sp, #576]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v11.16b
	orr	v29.16b, v12.16b, v29.16b
	and	v12.16b, v13.16b, v30.16b
	sshll2	v13.2d, v0.4s, #0
	movi	v10.4s, #7
	and	v2.16b, v2.16b, v3.16b
	and	v8.16b, v14.16b, v24.16b
	ldr	q24, [sp, #320]                 // 16-byte Folded Reload
	orr	v28.16b, v15.16b, v28.16b
	orr	v1.16b, v9.16b, v1.16b
	orr	v29.16b, v12.16b, v29.16b
	sshll	v0.2d, v0.2s, #0
	and	v9.16b, v13.16b, v24.16b
	orr	v2.16b, v2.16b, v31.16b
	ldr	q24, [sp, #224]                 // 16-byte Folded Reload
	cmgt	v30.4s, v10.4s, v17.4s
	ldr	q17, [sp, #336]                 // 16-byte Folded Reload
	orr	v26.16b, v28.16b, v26.16b
	orr	v1.16b, v8.16b, v1.16b
	cmgt	v6.4s, v10.4s, v6.4s
	cmgt	v16.4s, v10.4s, v16.4s
	and	v0.16b, v0.16b, v17.16b
	orr	v28.16b, v9.16b, v29.16b
	orr	v2.16b, v2.16b, v27.16b
	ushll	v29.2d, v30.2s, #0
	cmgt	v27.4s, v10.4s, v24.4s
	ldr	q24, [sp, #720]                 // 16-byte Folded Reload
	ldp	q12, q14, [sp, #288]            // 32-byte Folded Reload
	ldr	q11, [sp, #272]                 // 16-byte Folded Reload
	orr	v3.16b, v28.16b, v26.16b
	orr	v0.16b, v0.16b, v1.16b
	str	q2, [sp, #192]                  // 16-byte Folded Spill
	ushll2	v2.2d, v30.4s, #0
	and	v1.16b, v29.16b, v4.16b
	ldr	q4, [sp, #208]                  // 16-byte Folded Reload
	ushll2	v28.2d, v16.4s, #0
	ushll2	v29.2d, v27.4s, #0
	ushll	v16.2d, v16.2s, #0
	str	q3, [sp, #224]                  // 16-byte Folded Spill
	ldp	q3, q15, [sp, #464]             // 32-byte Folded Reload
	str	q0, [sp, #144]                  // 16-byte Folded Spill
	ushll2	v0.2d, v6.4s, #0
	and	v2.16b, v2.16b, v5.16b
	cmgt	v5.4s, v10.4s, v4.4s
	ldr	q4, [sp, #240]                  // 16-byte Folded Reload
	ushll	v27.2d, v27.2s, #0
	and	v28.16b, v28.16b, v12.16b
	and	v29.16b, v29.16b, v24.16b
	ushll	v6.2d, v6.2s, #0
	and	v0.16b, v0.16b, v15.16b
	cmgt	v4.4s, v10.4s, v4.4s
	cmgt	v18.4s, v10.4s, v18.4s
	ushll	v30.2d, v5.2s, #0
	ushll2	v5.2d, v5.4s, #0
	and	v27.16b, v27.16b, v3.16b
	ldp	q8, q9, [sp, #432]              // 32-byte Folded Reload
	ldr	q3, [sp, #704]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v2.16b
	and	v2.16b, v16.16b, v11.16b
	ushll2	v16.2d, v4.4s, #0
	ushll	v4.2d, v4.2s, #0
	orr	v28.16b, v29.16b, v28.16b
	and	v5.16b, v5.16b, v3.16b
	and	v29.16b, v30.16b, v9.16b
	ldr	q3, [sp, #768]                  // 16-byte Folded Reload
	and	v6.16b, v6.16b, v14.16b
	cmgt	v19.4s, v10.4s, v19.4s
	cmgt	v20.4s, v10.4s, v20.4s
	ushll	v31.2d, v18.2s, #0
	and	v30.16b, v4.16b, v8.16b
	and	v16.16b, v16.16b, v3.16b
	orr	v4.16b, v28.16b, v0.16b
	orr	v0.16b, v27.16b, v2.16b
	orr	v1.16b, v6.16b, v1.16b
	ushll2	v18.2d, v18.4s, #0
	ushll	v6.2d, v19.2s, #0
	ldr	q13, [sp, #624]                 // 16-byte Folded Reload
	ldr	q3, [sp, #256]                  // 16-byte Folded Reload
	orr	v27.16b, v30.16b, v29.16b
	ldp	q30, q29, [sp, #672]            // 32-byte Folded Reload
	orr	v2.16b, v16.16b, v5.16b
	sshll	v16.2d, v20.2s, #0
	orr	v5.16b, v0.16b, v1.16b
	ushll2	v0.2d, v19.4s, #0
	sshll2	v1.2d, v20.4s, #0
	cmgt	v20.4s, v10.4s, v23.4s
	and	v28.16b, v31.16b, v30.16b
	ldr	q31, [sp, #656]                 // 16-byte Folded Reload
	and	v18.16b, v18.16b, v29.16b
	and	v16.16b, v16.16b, v13.16b
	ldr	x19, [x5], #8
	and	v19.16b, v6.16b, v31.16b
	and	v1.16b, v1.16b, v21.16b
	add	x12, x12, #256
	orr	v6.16b, v18.16b, v2.16b
	cmgt	v2.4s, v10.4s, v22.4s
	ldr	q18, [sp, #640]                 // 16-byte Folded Reload
	orr	v23.16b, v28.16b, v27.16b
	orr	v16.16b, v16.16b, v19.16b
	sshll2	v19.2d, v20.4s, #0
	sshll	v20.2d, v20.2s, #0
	and	v0.16b, v0.16b, v18.16b
	cmgt	v18.4s, v10.4s, v3.4s
	sshll	v22.2d, v2.2s, #0
	sshll2	v2.2d, v2.4s, #0
	ldr	q3, [sp, #160]                  // 16-byte Folded Reload
	orr	v4.16b, v6.16b, v4.16b
	and	v20.16b, v20.16b, v7.16b
	ldr	q7, [sp, #560]                  // 16-byte Folded Reload
	ldur	q6, [x11, #-128]
	orr	v0.16b, v1.16b, v0.16b
	sshll2	v1.2d, v18.4s, #0
	sshll	v18.2d, v18.2s, #0
	and	v19.16b, v19.16b, v7.16b
	ldr	q7, [sp, #544]                  // 16-byte Folded Reload
	cmgt	v21.4s, v10.4s, v3.4s
	and	v22.16b, v22.16b, v25.16b
	ldr	q3, [sp, #128]                  // 16-byte Folded Reload
	str	q6, [sp, #208]                  // 16-byte Folded Spill
	and	v2.16b, v2.16b, v7.16b
	ldr	q7, [sp, #608]                  // 16-byte Folded Reload
	sshll2	v27.2d, v21.4s, #0
	sshll	v21.2d, v21.2s, #0
	cmgt	v3.4s, v10.4s, v3.4s
	and	v18.16b, v18.16b, v7.16b
	ldr	q7, [sp, #112]                  // 16-byte Folded Reload
	orr	v20.16b, v22.16b, v20.16b
	orr	v2.16b, v2.16b, v19.16b
	cmgt	v25.4s, v10.4s, v7.4s
	ldp	q26, q7, [sp, #576]             // 32-byte Folded Reload
	sshll	v28.2d, v3.2s, #0
	sshll2	v3.2d, v3.4s, #0
	and	v1.16b, v1.16b, v7.16b
	ldr	q7, [sp, #512]                  // 16-byte Folded Reload
	sshll	v22.2d, v25.2s, #0
	sshll2	v25.2d, v25.4s, #0
	and	v19.16b, v27.16b, v7.16b
	ldr	q7, [sp, #528]                  // 16-byte Folded Reload
	orr	v0.16b, v1.16b, v0.16b
	orr	v1.16b, v18.16b, v16.16b
	and	v18.16b, v28.16b, v26.16b
	and	v21.16b, v21.16b, v7.16b
	ldr	q7, [sp, #176]                  // 16-byte Folded Reload
	orr	v2.16b, v19.16b, v2.16b
	cmgt	v16.4s, v10.4s, v7.4s
	ldr	q7, [sp, #752]                  // 16-byte Folded Reload
	orr	v1.16b, v18.16b, v1.16b
	orr	v19.16b, v21.16b, v20.16b
	and	v3.16b, v3.16b, v7.16b
	ldr	q7, [sp, #368]                  // 16-byte Folded Reload
	and	v20.16b, v25.16b, v7.16b
	ldr	q7, [sp, #352]                  // 16-byte Folded Reload
	orr	v0.16b, v3.16b, v0.16b
	and	v21.16b, v22.16b, v7.16b
	orr	v22.16b, v23.16b, v5.16b
	sshll2	v5.2d, v16.4s, #0
	orr	v18.16b, v20.16b, v2.16b
	ldr	q2, [sp, #320]                  // 16-byte Folded Reload
	sshll	v16.2d, v16.2s, #0
	ldr	q7, [sp, #144]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v4.16b
	and	v20.16b, v5.16b, v2.16b
	ldr	q2, [sp, #192]                  // 16-byte Folded Reload
	orr	v3.16b, v21.16b, v19.16b
	and	v19.16b, v16.16b, v17.16b
	cmgt	v21.4s, v6.4s, #0
	ldur	q16, [x11, #-80]
	orr	v17.16b, v7.16b, v2.16b
	ldr	q2, [sp, #224]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v22.16b
	ldp	q5, q6, [x11, #-112]
	orr	v18.16b, v20.16b, v18.16b
	orr	v3.16b, v19.16b, v3.16b
	ushll	v19.2d, v21.2s, #0
	cmgt	v23.4s, v16.4s, #0
	orr	v2.16b, v17.16b, v2.16b
	ushll2	v7.2d, v21.4s, #0
	cmgt	v4.4s, v5.4s, #0
	cmgt	v20.4s, v6.4s, #0
	orr	v0.16b, v18.16b, v0.16b
	orr	v1.16b, v3.16b, v1.16b
	ushll2	v21.2d, v23.4s, #0
	str	q2, [sp, #256]                  // 16-byte Folded Spill
	ldr	q2, [sp, #736]                  // 16-byte Folded Reload
	ushll2	v17.2d, v4.4s, #0
	ushll2	v18.2d, v20.4s, #0
	ushll	v4.2d, v4.2s, #0
	and	v3.16b, v19.16b, v2.16b
	ldr	q2, [sp, #496]                  // 16-byte Folded Reload
	and	v21.16b, v21.16b, v24.16b
	orr	v0.16b, v1.16b, v0.16b
	ushll	v20.2d, v20.2s, #0
	and	v19.16b, v7.16b, v2.16b
	ldp	q2, q25, [x11, #-64]
	and	v17.16b, v17.16b, v15.16b
	and	v22.16b, v18.16b, v12.16b
	and	v4.16b, v4.16b, v14.16b
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	mov	v18.16b, v12.16b
	mov	v7.16b, v14.16b
	cmgt	v24.4s, v2.4s, #0
	str	q2, [sp, #160]                  // 16-byte Folded Spill
	cmgt	v1.4s, v25.4s, #0
	ldp	q2, q27, [x11, #-32]
	orr	v0.16b, v17.16b, v19.16b
	ushll	v19.2d, v23.2s, #0
	orr	v21.16b, v21.16b, v22.16b
	ldr	q17, [sp, #464]                 // 16-byte Folded Reload
	ushll	v22.2d, v24.2s, #0
	str	q25, [sp, #192]                 // 16-byte Folded Spill
	ushll	v23.2d, v1.2s, #0
	cmgt	v25.4s, v2.4s, #0
	str	q2, [sp, #128]                  // 16-byte Folded Spill
	orr	v3.16b, v4.16b, v3.16b
	and	v4.16b, v20.16b, v11.16b
	and	v19.16b, v19.16b, v17.16b
	orr	v2.16b, v21.16b, v0.16b
	and	v22.16b, v22.16b, v9.16b
	ldp	q21, q9, [x11]
	ushll2	v0.2d, v24.4s, #0
	ushll2	v1.2d, v1.4s, #0
	and	v23.16b, v23.16b, v8.16b
	ushll	v24.2d, v25.2s, #0
	str	q27, [sp, #96]                  // 16-byte Folded Spill
	cmgt	v27.4s, v27.4s, #0
	orr	v4.16b, v19.16b, v4.16b
	cmgt	v28.4s, v21.4s, #0
	ldr	q19, [sp, #704]                 // 16-byte Folded Reload
	ldr	q8, [sp, #768]                  // 16-byte Folded Reload
	ushll2	v25.2d, v25.4s, #0
	orr	v22.16b, v23.16b, v22.16b
	and	v0.16b, v0.16b, v19.16b
	and	v23.16b, v24.16b, v30.16b
	ushll	v24.2d, v27.2s, #0
	and	v1.16b, v1.16b, v8.16b
	orr	v3.16b, v4.16b, v3.16b
	ushll2	v4.2d, v27.4s, #0
	sshll	v27.2d, v28.2s, #0
	str	q9, [sp, #144]                  // 16-byte Folded Spill
	mov	v20.16b, v11.16b
	and	v30.16b, v24.16b, v31.16b
	orr	v0.16b, v1.16b, v0.16b
	and	v1.16b, v25.16b, v29.16b
	orr	v29.16b, v23.16b, v22.16b
	ldr	q23, [sp, #640]                 // 16-byte Folded Reload
	cmgt	v25.4s, v9.4s, #0
	sshll2	v22.2d, v28.4s, #0
	and	v27.16b, v27.16b, v13.16b
	ldp	q9, q24, [x11, #32]
	and	v28.16b, v4.16b, v23.16b
	ldr	q4, [sp, #416]                  // 16-byte Folded Reload
	orr	v29.16b, v29.16b, v3.16b
	ldp	q11, q13, [x11, #64]
	sshll	v31.2d, v25.2s, #0
	str	q9, [sp, #112]                  // 16-byte Folded Spill
	and	v8.16b, v22.16b, v4.16b
	cmgt	v9.4s, v9.4s, #0
	cmgt	v10.4s, v24.4s, #0
	orr	v3.16b, v27.16b, v30.16b
	sshll2	v25.2d, v25.4s, #0
	ldp	q22, q30, [sp, #592]            // 32-byte Folded Reload
	stp	q11, q13, [sp, #64]             // 32-byte Folded Spill
	cmgt	v11.4s, v11.4s, #0
	orr	v0.16b, v1.16b, v0.16b
	orr	v1.16b, v8.16b, v28.16b
	sshll	v28.2d, v9.2s, #0
	sshll2	v9.2d, v9.4s, #0
	cmgt	v12.4s, v13.4s, #0
	and	v27.16b, v31.16b, v30.16b
	sshll2	v31.2d, v10.4s, #0
	and	v30.16b, v25.16b, v22.16b
	ldr	q25, [sp, #560]                 // 16-byte Folded Reload
	sshll2	v8.2d, v11.4s, #0
	sshll	v10.2d, v10.2s, #0
	and	v28.16b, v28.16b, v26.16b
	sshll	v11.2d, v11.2s, #0
	sshll2	v13.2d, v12.4s, #0
	orr	v27.16b, v27.16b, v3.16b
	ldp	q3, q26, [x11, #96]
	and	v31.16b, v31.16b, v25.16b
	ldr	q25, [sp, #544]                 // 16-byte Folded Reload
	orr	v1.16b, v30.16b, v1.16b
	orr	v0.16b, v0.16b, v2.16b
	add	x11, x11, #256
	and	v8.16b, v8.16b, v25.16b
	ldp	q15, q25, [sp, #384]            // 32-byte Folded Reload
	str	q3, [sp, #48]                   // 16-byte Folded Spill
	cmgt	v14.4s, v3.4s, #0
	ldr	q3, [sp, #752]                  // 16-byte Folded Reload
	orr	v27.16b, v28.16b, v27.16b
	str	q26, [sp, #176]                 // 16-byte Folded Spill
	and	v30.16b, v9.16b, v3.16b
	and	v28.16b, v10.16b, v25.16b
	sshll	v10.2d, v12.2s, #0
	ldp	q3, q12, [sp, #512]             // 32-byte Folded Reload
	and	v9.16b, v11.16b, v15.16b
	orr	v2.16b, v27.16b, v29.16b
	orr	v31.16b, v8.16b, v31.16b
	sshll2	v11.2d, v14.4s, #0
	orr	v1.16b, v30.16b, v1.16b
	cmgt	v30.4s, v26.4s, #0
	and	v8.16b, v13.16b, v3.16b
	orr	v27.16b, v9.16b, v28.16b
	and	v28.16b, v10.16b, v12.16b
	str	q2, [sp, #224]                  // 16-byte Folded Spill
	movi	v2.4s, #11
	ldp	q3, q10, [sp, #352]             // 32-byte Folded Reload
	orr	v26.16b, v1.16b, v0.16b
	orr	v29.16b, v8.16b, v31.16b
	sshll	v31.2d, v14.2s, #0
	ldr	q1, [sp, #208]                  // 16-byte Folded Reload
	sshll2	v0.2d, v30.4s, #0
	ldp	q13, q14, [sp, #432]            // 32-byte Folded Reload
	and	v8.16b, v11.16b, v10.16b
	cmgt	v1.4s, v2.4s, v1.4s
	cmgt	v5.4s, v2.4s, v5.4s
	cmgt	v6.4s, v2.4s, v6.4s
	cmgt	v16.4s, v2.4s, v16.4s
	orr	v2.16b, v28.16b, v27.16b
	and	v27.16b, v31.16b, v3.16b
	orr	v28.16b, v8.16b, v29.16b
	ldr	q29, [sp, #320]                 // 16-byte Folded Reload
	ushll2	v31.2d, v5.4s, #0
	ushll2	v9.2d, v16.4s, #0
	ushll2	v8.2d, v6.4s, #0
	ushll	v5.2d, v5.2s, #0
	orr	v2.16b, v27.16b, v2.16b
	and	v0.16b, v0.16b, v29.16b
	ushll2	v29.2d, v1.4s, #0
	ushll	v1.2d, v1.2s, #0
	sshll	v27.2d, v30.2s, #0
	ushll	v6.2d, v6.2s, #0
	and	v30.16b, v8.16b, v18.16b
	and	v8.16b, v5.16b, v7.16b
	ldr	q5, [sp, #160]                  // 16-byte Folded Reload
	str	q2, [sp, #32]                   // 16-byte Folded Spill
	ldr	q2, [sp, #736]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v28.16b
	ushll	v16.2d, v16.2s, #0
	and	v6.16b, v6.16b, v20.16b
	and	v1.16b, v1.16b, v2.16b
	ldp	q2, q11, [sp, #480]             // 32-byte Folded Reload
	orr	v0.16b, v0.16b, v26.16b
	and	v16.16b, v16.16b, v17.16b
	and	v28.16b, v29.16b, v11.16b
	and	v29.16b, v31.16b, v2.16b
	ldr	q2, [sp, #720]                  // 16-byte Folded Reload
	str	q0, [sp, #208]                  // 16-byte Folded Spill
	orr	v1.16b, v8.16b, v1.16b
	and	v31.16b, v9.16b, v2.16b
	ldr	q2, [sp, #336]                  // 16-byte Folded Reload
	orr	v6.16b, v16.16b, v6.16b
	orr	v0.16b, v29.16b, v28.16b
	and	v9.16b, v27.16b, v2.16b
	movi	v2.4s, #11
	orr	v26.16b, v31.16b, v30.16b
	orr	v6.16b, v6.16b, v1.16b
	cmgt	v7.4s, v2.4s, v5.4s
	ldr	q5, [sp, #192]                  // 16-byte Folded Reload
	cmgt	v18.4s, v2.4s, v5.4s
	movi	v5.4s, #11
	ldr	q2, [sp, #128]                  // 16-byte Folded Reload
	ushll	v27.2d, v7.2s, #0
	ushll2	v28.2d, v7.4s, #0
	orr	v7.16b, v26.16b, v0.16b
	ushll2	v29.2d, v18.4s, #0
	ushll	v0.2d, v18.2s, #0
	cmgt	v17.4s, v5.4s, v2.4s
	ldr	q2, [sp, #96]                   // 16-byte Folded Reload
	cmgt	v18.4s, v5.4s, v21.4s
	and	v21.16b, v27.16b, v14.16b
	and	v20.16b, v28.16b, v19.16b
	cmgt	v24.4s, v5.4s, v24.4s
	cmgt	v16.4s, v5.4s, v2.4s
	ldr	q2, [sp, #768]                  // 16-byte Folded Reload
	and	v0.16b, v0.16b, v13.16b
	ushll	v27.2d, v17.2s, #0
	ushll2	v17.2d, v17.4s, #0
	sshll	v28.2d, v18.2s, #0
	and	v26.16b, v29.16b, v2.16b
	ldr	q2, [sp, #688]                  // 16-byte Folded Reload
	sshll2	v18.2d, v18.4s, #0
	ushll	v1.2d, v16.2s, #0
	orr	v0.16b, v0.16b, v21.16b
	ushll2	v16.2d, v16.4s, #0
	and	v17.16b, v17.16b, v2.16b
	ldr	q2, [sp, #672]                  // 16-byte Folded Reload
	orr	v20.16b, v26.16b, v20.16b
	and	v18.16b, v18.16b, v4.16b
	and	v21.16b, v27.16b, v2.16b
	ldr	q2, [sp, #656]                  // 16-byte Folded Reload
	and	v16.16b, v16.16b, v23.16b
	sshll2	v23.2d, v24.4s, #0
	and	v1.16b, v1.16b, v2.16b
	ldr	q2, [sp, #624]                  // 16-byte Folded Reload
	orr	v17.16b, v17.16b, v20.16b
	orr	v0.16b, v21.16b, v0.16b
	orr	v16.16b, v18.16b, v16.16b
	sshll	v18.2d, v24.2s, #0
	and	v26.16b, v28.16b, v2.16b
	ldr	q2, [sp, #144]                  // 16-byte Folded Reload
	cmgt	v19.4s, v5.4s, v2.4s
	ldr	q2, [sp, #64]                   // 16-byte Folded Reload
	and	v18.16b, v18.16b, v25.16b
	orr	v1.16b, v26.16b, v1.16b
	ldp	q25, q27, [sp, #544]            // 32-byte Folded Reload
	cmgt	v20.4s, v5.4s, v2.4s
	ldr	q2, [sp, #112]                  // 16-byte Folded Reload
	orr	v6.16b, v0.16b, v6.16b
	sshll2	v21.2d, v19.4s, #0
	sshll	v19.2d, v19.2s, #0
	cmgt	v4.4s, v5.4s, v2.4s
	ldr	q2, [sp, #608]                  // 16-byte Folded Reload
	and	v23.16b, v23.16b, v27.16b
	sshll	v24.2d, v20.2s, #0
	sshll2	v20.2d, v20.4s, #0
	and	v19.16b, v19.16b, v2.16b
	and	v21.16b, v21.16b, v22.16b
	ldr	q22, [sp, #80]                  // 16-byte Folded Reload
	sshll	v26.2d, v4.2s, #0
	sshll2	v4.2d, v4.4s, #0
	cmgt	v22.4s, v5.4s, v22.4s
	and	v20.16b, v20.16b, v25.16b
	ldr	q25, [sp, #48]                  // 16-byte Folded Reload
	orr	v1.16b, v19.16b, v1.16b
	ldr	q19, [sp, #752]                 // 16-byte Folded Reload
	orr	v16.16b, v21.16b, v16.16b
	cmgt	v25.4s, v5.4s, v25.4s
	and	v24.16b, v24.16b, v15.16b
	and	v19.16b, v4.16b, v19.16b
	ldr	q4, [sp, #576]                  // 16-byte Folded Reload
	sshll2	v27.2d, v22.4s, #0
	sshll	v22.2d, v22.2s, #0
	orr	v23.16b, v20.16b, v23.16b
	and	v21.16b, v26.16b, v4.16b
	ldr	q4, [sp, #512]                  // 16-byte Folded Reload
	sshll	v0.2d, v25.2s, #0
	orr	v24.16b, v24.16b, v18.16b
	orr	v18.16b, v19.16b, v16.16b
	and	v26.16b, v27.16b, v4.16b
	ldr	q4, [sp, #32]                   // 16-byte Folded Reload
	and	v22.16b, v22.16b, v12.16b
	orr	v20.16b, v21.16b, v1.16b
	and	v19.16b, v0.16b, v3.16b
	ldr	q0, [sp, #176]                  // 16-byte Folded Reload
	orr	v4.16b, v9.16b, v4.16b
	sshll2	v27.2d, v25.4s, #0
	ldp	q29, q1, [x10, #-96]
	cmgt	v31.4s, v5.4s, v0.4s
	ldp	q16, q28, [x10, #-128]
	orr	v0.16b, v20.16b, v6.16b
	str	q4, [sp, #192]                  // 16-byte Folded Spill
	orr	v4.16b, v17.16b, v7.16b
	orr	v17.16b, v22.16b, v24.16b
	orr	v23.16b, v26.16b, v23.16b
	and	v7.16b, v27.16b, v10.16b
	str	q1, [sp, #16]                   // 16-byte Folded Spill
	cmgt	v6.4s, v1.4s, #0
	cmgt	v1.4s, v29.4s, #0
	cmgt	v20.4s, v28.4s, #0
	orr	v3.16b, v18.16b, v4.16b
	cmgt	v21.4s, v16.4s, #0
	ldr	q26, [sp, #288]                 // 16-byte Folded Reload
	orr	v15.16b, v7.16b, v23.16b
	ldp	q18, q25, [sp, #464]            // 32-byte Folded Reload
	ushll2	v22.2d, v1.4s, #0
	ushll2	v23.2d, v20.4s, #0
	ushll	v1.2d, v1.2s, #0
	stp	q3, q0, [sp, #160]              // 32-byte Folded Spill
	orr	v0.16b, v19.16b, v17.16b
	ushll2	v19.2d, v6.4s, #0
	ushll2	v24.2d, v21.4s, #0
	ldp	q30, q27, [x10, #-64]
	ushll	v21.2d, v21.2s, #0
	ushll	v17.2d, v6.2s, #0
	str	q0, [sp, #128]                  // 16-byte Folded Spill
	ldp	q0, q3, [sp, #720]              // 32-byte Folded Reload
	and	v22.16b, v22.16b, v26.16b
	and	v10.16b, v23.16b, v25.16b
	and	v24.16b, v24.16b, v11.16b
	cmgt	v8.4s, v27.4s, #0
	and	v19.16b, v19.16b, v0.16b
	cmgt	v9.4s, v30.4s, #0
	and	v21.16b, v21.16b, v3.16b
	and	v3.16b, v17.16b, v18.16b
	ldr	q17, [sp, #272]                 // 16-byte Folded Reload
	ushll	v20.2d, v20.2s, #0
	ldp	q12, q4, [x10]
	orr	v24.16b, v10.16b, v24.16b
	orr	v19.16b, v19.16b, v22.16b
	and	v1.16b, v1.16b, v17.16b
	ushll	v11.2d, v8.2s, #0
	ldp	q23, q0, [x10, #-32]
	ushll	v10.2d, v9.2s, #0
	ldr	q6, [sp, #304]                  // 16-byte Folded Reload
	ushll2	v8.2d, v8.4s, #0
	stp	q12, q4, [sp, #32]              // 32-byte Folded Spill
	orr	v19.16b, v19.16b, v24.16b
	cmgt	v24.4s, v12.4s, #0
	orr	v12.16b, v3.16b, v1.16b
	ldr	q3, [sp, #768]                  // 16-byte Folded Reload
	cmgt	v22.4s, v23.4s, #0
	and	v20.16b, v20.16b, v6.16b
	and	v11.16b, v11.16b, v13.16b
	ushll2	v9.2d, v9.4s, #0
	and	v10.16b, v10.16b, v14.16b
	and	v8.16b, v8.16b, v3.16b
	ldr	q3, [sp, #704]                  // 16-byte Folded Reload
	cmgt	v1.4s, v0.4s, #0
	orr	v20.16b, v20.16b, v21.16b
	ushll	v21.2d, v22.2s, #0
	ushll2	v22.2d, v22.4s, #0
	and	v9.16b, v9.16b, v3.16b
	orr	v10.16b, v11.16b, v10.16b
	cmgt	v11.4s, v4.4s, #0
	ldp	q4, q3, [sp, #672]              // 32-byte Folded Reload
	sshll2	v7.2d, v31.4s, #0
	str	q0, [sp]                        // 16-byte Folded Spill
	orr	v0.16b, v12.16b, v20.16b
	sshll2	v20.2d, v24.4s, #0
	ushll2	v12.2d, v1.4s, #0
	sshll	v24.2d, v24.2s, #0
	ushll	v1.2d, v1.2s, #0
	and	v21.16b, v21.16b, v4.16b
	and	v22.16b, v22.16b, v3.16b
	ldr	q4, [sp, #320]                  // 16-byte Folded Reload
	ldr	q3, [sp, #416]                  // 16-byte Folded Reload
	orr	v8.16b, v8.16b, v9.16b
	sshll2	v9.2d, v11.4s, #0
	sshll	v11.2d, v11.2s, #0
	sshll	v31.2d, v31.2s, #0
	cmgt	v27.4s, v5.4s, v27.4s
	orr	v21.16b, v21.16b, v10.16b
	and	v10.16b, v7.16b, v4.16b
	and	v7.16b, v20.16b, v3.16b
	ldr	q3, [sp, #640]                  // 16-byte Folded Reload
	orr	v8.16b, v22.16b, v8.16b
	cmgt	v30.4s, v5.4s, v30.4s
	and	v11.16b, v11.16b, v2.16b
	and	v20.16b, v12.16b, v3.16b
	ldr	q3, [sp, #624]                  // 16-byte Folded Reload
	orr	v2.16b, v10.16b, v15.16b
	orr	v19.16b, v8.16b, v19.16b
	and	v12.16b, v24.16b, v3.16b
	ldr	q3, [sp, #656]                  // 16-byte Folded Reload
	ldp	q24, q22, [x10, #48]
	orr	v20.16b, v7.16b, v20.16b
	and	v1.16b, v1.16b, v3.16b
	ldr	q3, [sp, #592]                  // 16-byte Folded Reload
	str	q2, [sp, #144]                  // 16-byte Folded Spill
	and	v9.16b, v9.16b, v3.16b
	ldr	q3, [x10, #32]
	cmgt	v10.4s, v24.4s, #0
	orr	v1.16b, v12.16b, v1.16b
	cmgt	v12.4s, v22.4s, #0
	cmgt	v24.4s, v5.4s, v24.4s
	cmgt	v13.4s, v3.4s, #0
	str	q3, [sp, #96]                   // 16-byte Folded Spill
	orr	v3.16b, v21.16b, v0.16b
	orr	v8.16b, v9.16b, v20.16b
	ldp	q7, q0, [sp, #384]              // 32-byte Folded Reload
	orr	v2.16b, v11.16b, v1.16b
	sshll	v20.2d, v12.2s, #0
	ldp	q21, q1, [x10, #80]
	sshll	v9.2d, v13.2s, #0
	sshll2	v11.2d, v13.4s, #0
	sshll	v13.2d, v10.2s, #0
	cmgt	v14.4s, v21.4s, #0
	sshll2	v12.2d, v12.4s, #0
	and	v15.16b, v20.16b, v7.16b
	sshll2	v10.2d, v10.4s, #0
	ldr	q20, [sp, #544]                 // 16-byte Folded Reload
	and	v13.16b, v13.16b, v0.16b
	ldr	q0, [sp, #752]                  // 16-byte Folded Reload
	str	q1, [sp, #64]                   // 16-byte Folded Spill
	cmgt	v1.4s, v1.4s, #0
	and	v12.16b, v12.16b, v20.16b
	cmgt	v22.4s, v5.4s, v22.4s
	and	v11.16b, v11.16b, v0.16b
	ldp	q7, q0, [sp, #560]              // 32-byte Folded Reload
	cmgt	v21.4s, v5.4s, v21.4s
	and	v9.16b, v9.16b, v0.16b
	ldr	q0, [sp, #336]                  // 16-byte Folded Reload
	orr	v8.16b, v11.16b, v8.16b
	ldr	q11, [sp, #528]                 // 16-byte Folded Reload
	and	v10.16b, v10.16b, v7.16b
	and	v31.16b, v31.16b, v0.16b
	sshll	v0.2d, v14.2s, #0
	sshll2	v14.2d, v14.4s, #0
	orr	v2.16b, v9.16b, v2.16b
	orr	v9.16b, v15.16b, v13.16b
	sshll	v13.2d, v1.2s, #0
	sshll2	v1.2d, v1.4s, #0
	and	v0.16b, v0.16b, v11.16b
	cmgt	v11.4s, v5.4s, v16.4s
	ldr	q16, [sp, #128]                 // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v3.16b
	orr	v16.16b, v31.16b, v16.16b
	orr	v31.16b, v12.16b, v10.16b
	orr	v0.16b, v0.16b, v9.16b
	ushll	v3.2d, v11.2s, #0
	cmgt	v9.4s, v5.4s, v28.4s
	stp	q2, q16, [sp, #112]             // 32-byte Folded Spill
	orr	v2.16b, v8.16b, v19.16b
	ushll2	v8.2d, v11.4s, #0
	ldp	q19, q15, [sp, #352]            // 32-byte Folded Reload
	ldr	q16, [sp, #512]                 // 16-byte Folded Reload
	ldr	q28, [x10, #112]
	add	x10, x10, #256
	str	q2, [sp, #80]                   // 16-byte Folded Spill
	and	v2.16b, v13.16b, v19.16b
	and	v10.16b, v14.16b, v16.16b
	and	v1.16b, v1.16b, v15.16b
	ushll	v14.2d, v30.2s, #0
	orr	v0.16b, v2.16b, v0.16b
	orr	v31.16b, v10.16b, v31.16b
	cmgt	v10.4s, v5.4s, v29.4s
	ldr	q29, [sp, #16]                  // 16-byte Folded Reload
	ldr	q2, [sp, #496]                  // 16-byte Folded Reload
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	ldr	q0, [sp, #736]                  // 16-byte Folded Reload
	cmgt	v11.4s, v5.4s, v29.4s
	and	v2.16b, v8.16b, v2.16b
	ushll	v8.2d, v9.2s, #0
	cmgt	v29.4s, v28.4s, #0
	and	v0.16b, v3.16b, v0.16b
	ushll2	v3.2d, v9.4s, #0
	ushll2	v9.2d, v10.4s, #0
	ushll2	v12.2d, v11.4s, #0
	ushll	v10.2d, v10.2s, #0
	ushll	v11.2d, v11.2s, #0
	and	v8.16b, v8.16b, v6.16b
	sshll2	v13.2d, v29.4s, #0
	ldr	q6, [sp, #720]                  // 16-byte Folded Reload
	and	v3.16b, v3.16b, v25.16b
	and	v9.16b, v9.16b, v26.16b
	orr	v1.16b, v1.16b, v31.16b
	and	v12.16b, v12.16b, v6.16b
	and	v10.16b, v10.16b, v17.16b
	mov	v17.16b, v4.16b
	orr	v0.16b, v8.16b, v0.16b
	and	v8.16b, v13.16b, v4.16b
	and	v11.16b, v11.16b, v18.16b
	orr	v2.16b, v3.16b, v2.16b
	ushll	v3.2d, v27.2s, #0
	ushll2	v27.2d, v27.4s, #0
	ldp	q4, q6, [sp, #432]              // 32-byte Folded Reload
	orr	v31.16b, v12.16b, v9.16b
	orr	v18.16b, v8.16b, v1.16b
	ushll2	v1.2d, v30.4s, #0
	orr	v9.16b, v11.16b, v10.16b
	cmgt	v11.4s, v5.4s, v23.4s
	sshll	v29.2d, v29.2s, #0
	and	v3.16b, v3.16b, v4.16b
	ldr	q4, [sp]                        // 16-byte Folded Reload
	and	v10.16b, v14.16b, v6.16b
	orr	v26.16b, v9.16b, v0.16b
	orr	v23.16b, v31.16b, v2.16b
	cmgt	v12.4s, v5.4s, v4.4s
	ldr	q4, [sp, #32]                   // 16-byte Folded Reload
	ushll	v0.2d, v11.2s, #0
	orr	v2.16b, v3.16b, v10.16b
	ushll2	v31.2d, v11.4s, #0
	cmgt	v13.4s, v5.4s, v4.4s
	ldr	q4, [sp, #704]                  // 16-byte Folded Reload
	ushll2	v3.2d, v12.4s, #0
	ushll	v8.2d, v12.2s, #0
	and	v1.16b, v1.16b, v4.16b
	ldr	q4, [sp, #768]                  // 16-byte Folded Reload
	sshll2	v30.2d, v13.4s, #0
	sshll	v9.2d, v13.2s, #0
	and	v27.16b, v27.16b, v4.16b
	ldr	q4, [sp, #48]                   // 16-byte Folded Reload
	cmgt	v6.4s, v5.4s, v4.4s
	ldr	q4, [sp, #672]                  // 16-byte Folded Reload
	orr	v1.16b, v27.16b, v1.16b
	and	v0.16b, v0.16b, v4.16b
	ldr	q4, [sp, #640]                  // 16-byte Folded Reload
	sshll2	v10.2d, v6.4s, #0
	sshll	v6.2d, v6.2s, #0
	and	v3.16b, v3.16b, v4.16b
	ldr	q4, [sp, #416]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v2.16b
	ldr	q2, [sp, #656]                  // 16-byte Folded Reload
	and	v30.16b, v30.16b, v4.16b
	ldr	q4, [sp, #688]                  // 16-byte Folded Reload
	and	v2.16b, v8.16b, v2.16b
	sshll2	v8.2d, v24.4s, #0
	sshll	v24.2d, v24.2s, #0
	and	v27.16b, v31.16b, v4.16b
	ldr	q4, [sp, #624]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v26.16b
	orr	v3.16b, v30.16b, v3.16b
	and	v31.16b, v9.16b, v4.16b
	ldr	q4, [sp, #592]                  // 16-byte Folded Reload
	sshll2	v9.2d, v22.4s, #0
	orr	v1.16b, v27.16b, v1.16b
	and	v27.16b, v8.16b, v7.16b
	sshll	v22.2d, v22.2s, #0
	and	v30.16b, v10.16b, v4.16b
	ldr	q4, [sp, #96]                   // 16-byte Folded Reload
	orr	v2.16b, v31.16b, v2.16b
	sshll2	v31.2d, v21.4s, #0
	sshll	v21.2d, v21.2s, #0
	cmgt	v7.4s, v5.4s, v4.4s
	ldr	q4, [sp, #400]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v23.16b
	orr	v3.16b, v30.16b, v3.16b
	and	v30.16b, v9.16b, v20.16b
	and	v24.16b, v24.16b, v4.16b
	ldr	q4, [sp, #384]                  // 16-byte Folded Reload
	and	v31.16b, v31.16b, v16.16b
	and	v22.16b, v22.16b, v4.16b
	ldr	q4, [sp, #64]                   // 16-byte Folded Reload
	orr	v27.16b, v30.16b, v27.16b
	sshll	v30.2d, v7.2s, #0
	sshll2	v7.2d, v7.4s, #0
	cmgt	v20.4s, v5.4s, v4.4s
	ldr	q4, [sp, #608]                  // 16-byte Folded Reload
	orr	v22.16b, v22.16b, v24.16b
	orr	v27.16b, v31.16b, v27.16b
	and	v6.16b, v6.16b, v4.16b
	ldr	q4, [sp, #528]                  // 16-byte Folded Reload
	sshll	v24.2d, v20.2s, #0
	and	v21.16b, v21.16b, v4.16b
	ldr	q4, [sp, #336]                  // 16-byte Folded Reload
	orr	v2.16b, v6.16b, v2.16b
	sshll2	v6.2d, v20.4s, #0
	cmgt	v20.4s, v5.4s, v28.4s
	ldr	q5, [sp, #752]                  // 16-byte Folded Reload
	and	v28.16b, v29.16b, v4.16b
	orr	v21.16b, v21.16b, v22.16b
	and	v22.16b, v24.16b, v19.16b
	and	v7.16b, v7.16b, v5.16b
	ldr	q5, [sp, #576]                  // 16-byte Folded Reload
	sshll2	v24.2d, v20.4s, #0
	sshll	v20.2d, v20.2s, #0
	and	v6.16b, v6.16b, v15.16b
	and	v29.16b, v30.16b, v5.16b
	ldr	q5, [sp, #16]                   // 16-byte Folded Reload
	orr	v3.16b, v7.16b, v3.16b
	orr	v7.16b, v22.16b, v21.16b
	and	v21.16b, v24.16b, v17.16b
	orr	v25.16b, v28.16b, v5.16b
	and	v20.16b, v20.16b, v4.16b
	ldr	q4, [sp, #224]                  // 16-byte Folded Reload
	ldr	q5, [sp, #192]                  // 16-byte Folded Reload
	ldp	q17, q16, [sp, #112]            // 32-byte Folded Reload
	orr	v2.16b, v29.16b, v2.16b
	orr	v6.16b, v6.16b, v27.16b
	orr	v1.16b, v3.16b, v1.16b
	orr	v22.16b, v5.16b, v4.16b
	ldp	q5, q4, [sp, #144]              // 32-byte Folded Reload
	orr	v3.16b, v20.16b, v7.16b
	orr	v17.16b, v25.16b, v17.16b
	orr	v0.16b, v2.16b, v0.16b
	orr	v2.16b, v21.16b, v6.16b
	ldr	q6, [sp, #208]                  // 16-byte Folded Reload
	orr	v4.16b, v5.16b, v4.16b
	ldr	q5, [sp, #176]                  // 16-byte Folded Reload
	orr	v6.16b, v22.16b, v6.16b
	orr	v5.16b, v16.16b, v5.16b
	ldr	q16, [sp, #80]                  // 16-byte Folded Reload
	orr	v1.16b, v2.16b, v1.16b
	orr	v0.16b, v3.16b, v0.16b
	orr	v16.16b, v18.16b, v16.16b
	ext	v2.16b, v6.16b, v6.16b, #8
	ldr	q18, [sp, #256]                 // 16-byte Folded Reload
	orr	v4.16b, v5.16b, v4.16b
	orr	v0.16b, v0.16b, v1.16b
	ext	v5.16b, v18.16b, v18.16b, #8
	orr	v7.16b, v17.16b, v16.16b
	ldr	q17, [sp, #240]                 // 16-byte Folded Reload
	ext	v3.16b, v4.16b, v4.16b, #8
	orr	v2.8b, v6.8b, v2.8b
	ext	v16.16b, v17.16b, v17.16b, #8
	ext	v1.16b, v7.16b, v7.16b, #8
	orr	v5.8b, v18.8b, v5.8b
	fmov	x16, d2
	orr	v3.8b, v4.8b, v3.8b
	ext	v4.16b, v0.16b, v0.16b, #8
	orr	v16.8b, v17.8b, v16.8b
	fmov	x14, d5
	orr	v1.8b, v7.8b, v1.8b
	fmov	x17, d3
	orr	v0.8b, v0.8b, v4.8b
	fmov	x15, d16
	fmov	x2, d1
	and	x16, x16, x17
	fmov	x17, d0
	and	x16, x16, x0
	and	x14, x14, x15
	and	x15, x16, x19
	eor	x0, x16, x0
	and	x14, x14, x18
	orr	x15, x15, x0
	eor	x18, x14, x18
	and	x17, x2, x17
	and	x15, x15, x14
	and	x17, x17, x19
	orr	x15, x15, x18
	and	x14, x17, x14
	str	x15, [x8], #8
	and	x14, x14, x16
	str	x14, [x7], #8
	b.ne	.LBB0_2
// %bb.3:
	add	sp, sp, #784
	ldp	x29, x19, [sp, #64]             // 16-byte Folded Reload
	ldp	d9, d8, [sp, #48]               // 16-byte Folded Reload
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
