	.text
	.file	"action-roll-k.c"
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
	stp	d15, d14, [sp, #-160]!          // 16-byte Folded Spill
	stp	d13, d12, [sp, #16]             // 16-byte Folded Spill
	stp	d11, d10, [sp, #32]             // 16-byte Folded Spill
	stp	d9, d8, [sp, #48]               // 16-byte Folded Spill
	stp	x29, x30, [sp, #64]             // 16-byte Folded Spill
	stp	x28, x27, [sp, #80]             // 16-byte Folded Spill
	stp	x26, x25, [sp, #96]             // 16-byte Folded Spill
	stp	x24, x23, [sp, #112]            // 16-byte Folded Spill
	stp	x22, x21, [sp, #128]            // 16-byte Folded Spill
	stp	x20, x19, [sp, #144]            // 16-byte Folded Spill
	sub	sp, sp, #2400
	str	x7, [sp, #40]                   // 8-byte Folded Spill
	ldr	x7, [sp, #2576]
	cmp	x7, #1
	b.lt	.LBB0_9
// %bb.1:
	ldr	x10, [sp, #2600]
	ldr	x8, [sp, #2592]
	adrp	x11, .LCPI0_1
	adrp	x12, .LCPI0_2
	adrp	x13, .LCPI0_30
	adrp	x14, .LCPI0_31
	stp	x8, x10, [sp, #24]              // 16-byte Folded Spill
	ldr	x10, [sp, #2568]
	ldr	x8, [sp, #2560]
	mov	x16, xzr
	mov	x9, xzr
	add	x15, sp, #2144
	stp	x8, x10, [sp, #8]               // 16-byte Folded Spill
	adrp	x10, .LCPI0_0
	mov	w17, #1                         // =0x1
	ldr	q0, [x10, :lo12:.LCPI0_0]
	adrp	x10, .LCPI0_3
	add	x18, sp, #1632
	add	x19, sp, #1888
	add	x20, sp, #1376
	mov	x21, x4
	str	q0, [sp, #1328]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_1]
	adrp	x11, .LCPI0_4
	mov	x22, x0
	mov	x23, x2
	str	q0, [sp, #1312]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_2]
	adrp	x12, .LCPI0_5
	str	q0, [sp, #1296]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_3]
	adrp	x10, .LCPI0_6
	str	q0, [sp, #1280]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_4]
	adrp	x11, .LCPI0_7
	str	q0, [sp, #1264]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_5]
	adrp	x12, .LCPI0_8
	str	q0, [sp, #1248]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_6]
	adrp	x10, .LCPI0_9
	str	q0, [sp, #1232]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_7]
	adrp	x11, .LCPI0_10
	str	q0, [sp, #1216]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_8]
	adrp	x12, .LCPI0_11
	str	q0, [sp, #1200]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_9]
	adrp	x10, .LCPI0_12
	str	q0, [sp, #1184]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_10]
	adrp	x11, .LCPI0_13
	str	q0, [sp, #1168]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_11]
	adrp	x12, .LCPI0_14
	str	q0, [sp, #1152]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_12]
	adrp	x10, .LCPI0_15
	str	q0, [sp, #912]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_13]
	adrp	x11, .LCPI0_16
	str	q0, [sp, #1136]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_14]
	adrp	x12, .LCPI0_17
	str	q0, [sp, #1360]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_15]
	adrp	x10, .LCPI0_18
	str	q0, [sp, #1120]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_16]
	adrp	x11, .LCPI0_19
	str	q0, [sp, #1104]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_17]
	adrp	x12, .LCPI0_20
	str	q0, [sp, #1344]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_18]
	adrp	x10, .LCPI0_21
	str	q0, [sp, #1088]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_19]
	adrp	x11, .LCPI0_22
	str	q0, [sp, #1072]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_20]
	adrp	x12, .LCPI0_23
	str	q0, [sp, #1056]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_21]
	adrp	x10, .LCPI0_24
	str	q0, [sp, #1040]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_22]
	adrp	x11, .LCPI0_25
	str	q0, [sp, #1024]                 // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_23]
	adrp	x12, .LCPI0_26
	str	q0, [sp, #1008]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_24]
	adrp	x10, .LCPI0_27
	str	q0, [sp, #992]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_25]
	adrp	x11, .LCPI0_28
	str	q0, [sp, #976]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_26]
	adrp	x12, .LCPI0_29
	str	q0, [sp, #960]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_27]
	str	q0, [sp, #944]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_28]
	str	q0, [sp, #928]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_29]
	str	q0, [sp, #896]                  // 16-byte Folded Spill
	ldr	q0, [x13, :lo12:.LCPI0_30]
	str	q0, [sp, #880]                  // 16-byte Folded Spill
	ldr	q0, [x14, :lo12:.LCPI0_31]
	str	q0, [sp, #864]                  // 16-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
	sub	x10, x7, x16
	lsl	x24, x9, #3
	mov	x8, #-1                         // =0xffffffffffffffff
	lsl	x12, x8, x10
	lsl	x11, x16, #2
	mov	x14, xzr
	ldr	x28, [x1, x24]
	ldr	x29, [x3, x24]
	ldr	x30, [x5, x24]
	mov	x27, xzr
	mvn	x25, x12
	add	x13, x0, x11
	add	x12, x2, x11
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x26, x14, #2
	ldr	w8, [x22, x26]
	ldr	w26, [x23, x26]
	cmn	w8, w26
	cset	w8, vc
	lsl	x8, x8, x14
	add	x14, x14, #1
	cmp	x14, #64
	orr	x27, x8, x27
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q0, q3, [x12]
	cmp	x10, #63
	ldp	q1, q2, [x13]
	add	x10, x4, x16, lsl #2
	ldp	q5, q7, [x12, #32]
	mov	x26, xzr
	ldp	q17, q18, [x13, #192]
	mov	x14, xzr
	add	v0.4s, v0.4s, v1.4s
	ldp	q1, q6, [x13, #32]
	add	v2.4s, v3.4s, v2.4s
	ldp	q3, q16, [x12, #64]
	ldp	q19, q20, [x12, #192]
	csinv	x25, x25, xzr, le
	add	v1.4s, v5.4s, v1.4s
	add	v5.4s, v7.4s, v6.4s
	ldp	q6, q7, [x13, #64]
	str	q0, [sp, #2144]
	str	q2, [sp, #2160]
	add	v0.4s, v3.4s, v6.4s
	add	v2.4s, v16.4s, v7.4s
	str	q1, [sp, #2176]
	str	q5, [sp, #2192]
	ldp	q1, q3, [x13, #96]
	ldp	q5, q6, [x12, #96]
	str	q0, [sp, #2208]
	ldp	q7, q0, [x13, #128]
	str	q2, [sp, #2224]
	ldp	q16, q2, [x12, #128]
	add	v1.4s, v5.4s, v1.4s
	add	v3.4s, v6.4s, v3.4s
	add	v5.4s, v16.4s, v7.4s
	add	v0.4s, v2.4s, v0.4s
	ldp	q2, q6, [x13, #160]
	ldp	q7, q16, [x12, #160]
	str	q3, [sp, #2256]
	str	q1, [sp, #2240]
	add	v1.4s, v19.4s, v17.4s
	str	q5, [sp, #2272]
	add	v6.4s, v16.4s, v6.4s
	ldp	q5, q16, [x13, #224]
	str	q0, [sp, #2288]
	ldp	q3, q0, [x12, #224]
	add	v2.4s, v7.4s, v2.4s
	add	v7.4s, v20.4s, v18.4s
	str	q1, [sp, #2336]
	add	v3.4s, v3.4s, v5.4s
	add	v0.4s, v0.4s, v16.4s
	str	q6, [sp, #2320]
	str	q2, [sp, #2304]
	str	q7, [sp, #2352]
	str	q3, [sp, #2368]
	str	q0, [sp, #2384]
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x8, x26, #2
	ldr	w12, [x15, x8]
	ldr	w8, [x21, x8]
	cmn	w12, w8
	cset	w8, vc
	lsl	x8, x8, x26
	add	x26, x26, #1
	cmp	x26, #64
	orr	x14, x8, x14
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q1, q0, [x10, #224]
	mov	x26, xzr
	ldr	q2, [sp, #2384]
	ldr	q3, [sp, #2368]
	ldr	q7, [sp, #2320]
	ldp	q6, q5, [x10, #160]
	ldr	q16, [sp, #2304]
	add	v4.4s, v0.4s, v2.4s
	add	v0.4s, v1.4s, v3.4s
	ldr	q2, [sp, #2352]
	ldr	q3, [sp, #2336]
	ldr	q19, [sp, #2288]
	ldr	q20, [sp, #2272]
	ldr	q24, [sp, #2176]
	ldr	q23, [sp, #2192]
	ldr	q30, [sp, #1056]                // 16-byte Folded Reload
	ldr	q12, [sp, #1040]                // 16-byte Folded Reload
	ldr	q31, [sp, #1024]                // 16-byte Folded Reload
	ldr	x8, [sp, #8]                    // 8-byte Folded Reload
	stp	q0, q4, [sp, #832]              // 32-byte Folded Spill
	ldr	q8, [sp, #1072]                 // 16-byte Folded Reload
	ldr	q13, [sp, #1120]                // 16-byte Folded Reload
	ldp	q1, q0, [x10, #192]
	ldp	q18, q17, [x10, #128]
	add	v4.4s, v0.4s, v2.4s
	add	v2.4s, v1.4s, v3.4s
	add	v0.4s, v5.4s, v7.4s
	add	v1.4s, v17.4s, v19.4s
	ldp	q3, q17, [x10, #96]
	stp	q0, q2, [sp, #768]              // 32-byte Folded Spill
	add	v0.4s, v6.4s, v16.4s
	ldp	q6, q5, [x10, #64]
	ldp	q16, q7, [x10, #32]
	stp	q0, q4, [sp, #800]              // 32-byte Folded Spill
	add	v0.4s, v18.4s, v20.4s
	ldr	q18, [sp, #2256]
	add	v4.4s, v17.4s, v18.4s
	stp	q0, q1, [sp, #736]              // 32-byte Folded Spill
	ldp	q0, q2, [x10]
	add	x10, x6, x11
	ldr	q1, [sp, #2240]
	add	x11, x8, x11
	ldp	q20, q19, [x10, #32]
	str	q4, [sp, #640]                  // 16-byte Folded Spill
	ldp	q22, q21, [x10]
	mvni	v4.4s, #128, lsl #24
	add	v1.4s, v3.4s, v1.4s
	ldr	q28, [x11, #32]
	str	q19, [sp, #576]                 // 16-byte Folded Spill
	stp	q21, q20, [sp, #528]            // 32-byte Folded Spill
	cmeq	v17.4s, v19.4s, v4.4s
	cmeq	v18.4s, v21.4s, v4.4s
	ldr	q19, [sp, #2224]
	ldr	q21, [sp, #2208]
	str	q22, [sp, #256]                 // 16-byte Folded Spill
	str	q1, [sp, #512]                  // 16-byte Folded Spill
	cmeq	v22.4s, v22.4s, v4.4s
	cmeq	v20.4s, v20.4s, v4.4s
	add	v3.4s, v5.4s, v19.4s
	add	v1.4s, v6.4s, v21.4s
	ushll2	v6.2d, v18.4s, #0
	ldr	q4, [sp, #896]                  // 16-byte Folded Reload
	ldr	q19, [sp, #2144]
	str	q28, [sp, #144]                 // 16-byte Folded Spill
	ushll	v21.2d, v22.2s, #0
	add	v0.4s, v0.4s, v19.4s
	stp	q1, q3, [sp, #592]              // 32-byte Folded Spill
	add	v1.4s, v16.4s, v24.4s
	ushll	v16.2d, v18.2s, #0
	ldr	q18, [sp, #2160]
	add	v3.4s, v7.4s, v23.4s
	ushll2	v7.2d, v22.4s, #0
	ldp	q22, q5, [x10, #64]
	add	v2.4s, v2.4s, v18.4s
	mov	v18.16b, v4.16b
	stp	q0, q2, [sp, #192]              // 32-byte Folded Spill
	ldp	q24, q26, [sp, #992]            // 32-byte Folded Reload
	stp	q1, q3, [sp, #224]              // 32-byte Folded Spill
	ushll2	v1.2d, v17.4s, #0
	ushll2	v3.2d, v20.4s, #0
	str	q5, [sp, #720]                  // 16-byte Folded Spill
	ushll	v17.2d, v17.2s, #0
	ushll	v20.2d, v20.2s, #0
	bic	v2.16b, v4.16b, v6.16b
	ldr	q4, [sp, #864]                  // 16-byte Folded Reload
	str	q22, [sp, #688]                 // 16-byte Folded Spill
	bic	v6.16b, v4.16b, v7.16b
	mov	v29.16b, v4.16b
	mvni	v4.4s, #128, lsl #24
	cmeq	v0.4s, v5.4s, v4.4s
	ldr	q5, [sp, #976]                  // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v6.16b
	bic	v1.16b, v5.16b, v1.16b
	mov	v11.16b, v5.16b
	ldr	q5, [sp, #960]                  // 16-byte Folded Reload
	ushll2	v6.2d, v0.4s, #0
	bic	v3.16b, v5.16b, v3.16b
	mov	v14.16b, v5.16b
	ldr	q5, [sp, #928]                  // 16-byte Folded Reload
	bic	v7.16b, v5.16b, v16.16b
	mov	v19.16b, v5.16b
	ldr	q5, [sp, #880]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v3.16b
	bic	v16.16b, v5.16b, v21.16b
	cmeq	v21.4s, v22.4s, v4.4s
	ldr	q4, [sp, #944]                  // 16-byte Folded Reload
	mov	v9.16b, v5.16b
	ushll	v22.2d, v0.2s, #0
	ldp	q5, q25, [x10, #96]
	orr	v1.16b, v1.16b, v2.16b
	orr	v0.16b, v7.16b, v16.16b
	bic	v16.16b, v24.16b, v17.16b
	bic	v17.16b, v4.16b, v20.16b
	mov	v20.16b, v4.16b
	mvni	v4.4s, #128, lsl #24
	ushll	v3.2d, v21.2s, #0
	ushll2	v7.2d, v21.4s, #0
	stp	q25, q5, [sp, #656]             // 32-byte Folded Spill
	bic	v2.16b, v12.16b, v6.16b
	str	q1, [sp, #624]                  // 16-byte Folded Spill
	bic	v1.16b, v30.16b, v22.16b
	cmeq	v21.4s, v5.4s, v4.4s
	bic	v3.16b, v26.16b, v3.16b
	cmeq	v25.4s, v25.4s, v4.4s
	bic	v6.16b, v31.16b, v7.16b
	ldp	q5, q10, [x10, #128]
	orr	v7.16b, v16.16b, v17.16b
	cmeq	v28.4s, v28.4s, v4.4s
	ushll	v16.2d, v21.2s, #0
	ushll2	v17.2d, v21.4s, #0
	ldr	q21, [sp, #1088]                // 16-byte Folded Reload
	str	q5, [sp, #704]                  // 16-byte Folded Spill
	cmeq	v23.4s, v5.4s, v4.4s
	orr	v2.16b, v2.16b, v6.16b
	orr	v1.16b, v1.16b, v3.16b
	ldp	q5, q22, [x11]
	bic	v3.16b, v8.16b, v16.16b
	bic	v6.16b, v21.16b, v17.16b
	orr	v0.16b, v7.16b, v0.16b
	sshll	v16.2d, v23.2s, #0
	ushll	v17.2d, v25.2s, #0
	str	q10, [sp, #560]                 // 16-byte Folded Spill
	stp	q5, q22, [sp, #160]             // 32-byte Folded Spill
	cmeq	v7.4s, v22.4s, v4.4s
	ldr	q22, [sp, #1344]                // 16-byte Folded Reload
	str	q0, [sp, #128]                  // 16-byte Folded Spill
	cmeq	v0.4s, v5.4s, v4.4s
	orr	v5.16b, v3.16b, v1.16b
	sshll2	v1.2d, v23.4s, #0
	ushll2	v3.2d, v25.4s, #0
	orr	v2.16b, v6.16b, v2.16b
	ldr	q25, [sp, #1104]                // 16-byte Folded Reload
	ldr	q23, [sp, #1360]                // 16-byte Folded Reload
	stp	q2, q5, [sp, #80]               // 32-byte Folded Spill
	bic	v2.16b, v13.16b, v16.16b
	bic	v6.16b, v25.16b, v17.16b
	ushll2	v16.2d, v0.4s, #0
	ushll2	v17.2d, v7.4s, #0
	bic	v27.16b, v23.16b, v1.16b
	bic	v3.16b, v22.16b, v3.16b
	ushll	v0.2d, v0.2s, #0
	ushll	v7.2d, v7.2s, #0
	ldr	q1, [x11, #48]
	orr	v2.16b, v2.16b, v6.16b
	bic	v6.16b, v29.16b, v16.16b
	bic	v16.16b, v18.16b, v17.16b
	ushll2	v29.2d, v28.4s, #0
	orr	v3.16b, v27.16b, v3.16b
	bic	v17.16b, v9.16b, v0.16b
	cmeq	v27.4s, v1.4s, v4.4s
	bic	v7.16b, v19.16b, v7.16b
	ldp	q0, q15, [x11, #64]
	str	q1, [sp, #112]                  // 16-byte Folded Spill
	mvni	v19.4s, #128, lsl #24
	ldp	q5, q18, [x11, #128]
	stp	q3, q0, [sp, #48]               // 32-byte Folded Spill
	orr	v3.16b, v16.16b, v6.16b
	ushll	v6.2d, v28.2s, #0
	ushll2	v16.2d, v27.4s, #0
	ushll	v28.2d, v27.2s, #0
	cmeq	v9.4s, v0.4s, v4.4s
	orr	v7.16b, v7.16b, v17.16b
	bic	v17.16b, v14.16b, v29.16b
	cmeq	v29.4s, v15.4s, v4.4s
	cmeq	v27.4s, v10.4s, v4.4s
	ldp	q0, q1, [x11, #96]
	bic	v6.16b, v20.16b, v6.16b
	bic	v28.16b, v24.16b, v28.16b
	bic	v16.16b, v11.16b, v16.16b
	ushll	v10.2d, v9.2s, #0
	ushll	v11.2d, v29.2s, #0
	ushll2	v9.2d, v9.4s, #0
	ushll2	v29.2d, v29.4s, #0
	sshll	v4.2d, v27.2s, #0
	str	q0, [sp, #432]                  // 16-byte Folded Spill
	cmeq	v14.4s, v0.4s, v19.4s
	ldr	q0, [sp, #912]                  // 16-byte Folded Reload
	orr	v16.16b, v16.16b, v17.16b
	orr	v6.16b, v28.16b, v6.16b
	bic	v17.16b, v26.16b, v10.16b
	bic	v28.16b, v30.16b, v11.16b
	bic	v4.16b, v0.16b, v4.16b
	mov	v26.16b, v0.16b
	bic	v0.16b, v31.16b, v9.16b
	bic	v29.16b, v12.16b, v29.16b
	cmeq	v9.4s, v1.4s, v19.4s
	stp	q18, q1, [sp, #384]             // 32-byte Folded Spill
	cmeq	v1.4s, v5.4s, v19.4s
	ushll	v11.2d, v14.2s, #0
	str	q5, [sp, #352]                  // 16-byte Folded Spill
	orr	v17.16b, v28.16b, v17.16b
	ushll2	v28.2d, v14.4s, #0
	orr	v24.16b, v16.16b, v3.16b
	orr	v14.16b, v6.16b, v7.16b
	orr	v5.16b, v29.16b, v0.16b
	ushll2	v3.2d, v9.4s, #0
	sshll2	v6.2d, v1.4s, #0
	ldp	q0, q16, [x11, #176]
	bic	v11.16b, v8.16b, v11.16b
	orr	v10.16b, v4.16b, v2.16b
	bic	v7.16b, v21.16b, v28.16b
	ushll	v29.2d, v9.2s, #0
	cmeq	v9.4s, v18.4s, v19.4s
	bic	v3.16b, v22.16b, v3.16b
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	sshll	v4.2d, v1.2s, #0
	bic	v2.16b, v23.16b, v6.16b
	cmeq	v0.4s, v0.4s, v19.4s
	cmeq	v1.4s, v16.4s, v19.4s
	orr	v20.16b, v11.16b, v17.16b
	str	q16, [sp, #368]                 // 16-byte Folded Spill
	ldr	q17, [x11, #208]
	orr	v18.16b, v7.16b, v5.16b
	ldr	q5, [x11, #160]
	sshll2	v7.2d, v9.4s, #0
	orr	v16.16b, v2.16b, v3.16b
	bic	v3.16b, v25.16b, v29.16b
	bic	v4.16b, v13.16b, v4.16b
	sshll2	v2.2d, v0.4s, #0
	ldr	q6, [sp, #1136]                 // 16-byte Folded Reload
	ldr	q21, [sp, #1184]                // 16-byte Folded Reload
	stp	q5, q17, [sp, #320]             // 32-byte Folded Spill
	cmeq	v29.4s, v5.4s, v19.4s
	sshll2	v5.2d, v1.4s, #0
	sshll	v1.2d, v1.2s, #0
	bic	v7.16b, v6.16b, v7.16b
	mov	v8.16b, v6.16b
	sshll	v6.2d, v0.2s, #0
	cmeq	v0.4s, v17.4s, v19.4s
	orr	v17.16b, v4.16b, v3.16b
	bic	v3.16b, v21.16b, v2.16b
	ldr	q2, [sp, #1232]                 // 16-byte Folded Reload
	mov	v31.16b, v21.16b
	ldr	q22, [sp, #1200]                // 16-byte Folded Reload
	ldr	q21, [sp, #1216]                // 16-byte Folded Reload
	ldp	q23, q12, [x11, #224]
	bic	v5.16b, v2.16b, v5.16b
	mov	v30.16b, v2.16b
	sshll2	v2.2d, v0.4s, #0
	sshll	v4.2d, v9.2s, #0
	orr	v16.16b, v7.16b, v16.16b
	bic	v7.16b, v22.16b, v6.16b
	bic	v6.16b, v21.16b, v1.16b
	sshll	v1.2d, v0.2s, #0
	ldr	q0, [sp, #1248]                 // 16-byte Folded Reload
	orr	v5.16b, v5.16b, v3.16b
	ldr	q3, [sp, #1264]                 // 16-byte Folded Reload
	sshll2	v9.2d, v29.4s, #0
	bic	v2.16b, v0.16b, v2.16b
	cmeq	v0.4s, v23.4s, v19.4s
	bic	v4.16b, v26.16b, v4.16b
	orr	v6.16b, v6.16b, v7.16b
	bic	v1.16b, v3.16b, v1.16b
	ldr	q28, [sp, #1168]                // 16-byte Folded Reload
	stp	q12, q23, [sp, #288]            // 32-byte Folded Spill
	mov	v11.16b, v26.16b
	orr	v23.16b, v20.16b, v14.16b
	orr	v2.16b, v2.16b, v5.16b
	sshll2	v5.2d, v0.4s, #0
	orr	v7.16b, v4.16b, v17.16b
	orr	v4.16b, v1.16b, v6.16b
	ldr	q1, [sp, #1296]                 // 16-byte Folded Reload
	bic	v9.16b, v28.16b, v9.16b
	mov	v26.16b, v3.16b
	orr	v25.16b, v18.16b, v24.16b
	sshll	v6.2d, v29.2s, #0
	ldp	q3, q29, [x10, #160]
	bic	v5.16b, v1.16b, v5.16b
	ldp	q20, q24, [x10, #192]
	ldr	q1, [sp, #1152]                 // 16-byte Folded Reload
	sshll	v0.2d, v0.2s, #0
	orr	v16.16b, v9.16b, v16.16b
	cmeq	v17.4s, v12.4s, v19.4s
	cmeq	v9.4s, v29.4s, v19.4s
	cmeq	v14.4s, v3.4s, v19.4s
	bic	v6.16b, v1.16b, v6.16b
	stp	q29, q20, [sp, #448]            // 32-byte Folded Spill
	cmeq	v20.4s, v20.4s, v19.4s
	mov	v19.16b, v1.16b
	ldr	q1, [sp, #1280]                 // 16-byte Folded Reload
	stp	q24, q3, [sp, #480]             // 32-byte Folded Spill
	sshll2	v18.2d, v17.4s, #0
	sshll	v17.2d, v17.2s, #0
	orr	v2.16b, v5.16b, v2.16b
	sshll2	v5.2d, v27.4s, #0
	bic	v3.16b, v1.16b, v0.16b
	ldr	q0, [sp, #1312]                 // 16-byte Folded Reload
	sshll	v1.2d, v14.2s, #0
	sshll	v27.2d, v20.2s, #0
	mvni	v29.4s, #128, lsl #24
	orr	v6.16b, v6.16b, v7.16b
	bic	v18.16b, v0.16b, v18.16b
	sshll	v0.2d, v9.2s, #0
	orr	v7.16b, v16.16b, v25.16b
	orr	v3.16b, v3.16b, v4.16b
	ldr	q4, [sp, #1328]                 // 16-byte Folded Reload
	bic	v1.16b, v19.16b, v1.16b
	bic	v5.16b, v8.16b, v5.16b
	bic	v16.16b, v21.16b, v27.16b
	movi	v27.4s, #10
	bic	v4.16b, v4.16b, v17.16b
	orr	v2.16b, v18.16b, v2.16b
	bic	v0.16b, v22.16b, v0.16b
	ldp	q19, q18, [sp, #80]             // 32-byte Folded Reload
	cmeq	v17.4s, v24.4s, v29.4s
	orr	v6.16b, v6.16b, v23.16b
	orr	v1.16b, v1.16b, v10.16b
	movi	v24.4s, #1
	orr	v3.16b, v4.16b, v3.16b
	ldp	q4, q22, [sp, #128]             // 32-byte Folded Reload
	orr	v21.16b, v16.16b, v0.16b
	str	q17, [sp, #272]                 // 16-byte Folded Spill
	sshll2	v16.2d, v14.4s, #0
	orr	v7.16b, v2.16b, v7.16b
	orr	v18.16b, v18.16b, v4.16b
	ldr	q4, [sp, #624]                  // 16-byte Folded Reload
	sshll2	v2.2d, v20.4s, #0
	orr	v8.16b, v3.16b, v6.16b
	sshll2	v3.2d, v9.4s, #0
	ldr	q25, [sp, #64]                  // 16-byte Folded Reload
	orr	v4.16b, v19.16b, v4.16b
	bic	v14.16b, v28.16b, v16.16b
	add	v13.4s, v25.4s, v24.4s
	ldr	q23, [sp, #112]                 // 16-byte Folded Reload
	and	x11, x30, x25
	bic	v12.16b, v31.16b, v3.16b
	add	v22.4s, v22.4s, v24.4s
	str	q4, [sp, #624]                  // 16-byte Folded Spill
	ldr	q4, [sp, #48]                   // 16-byte Folded Reload
	add	v23.4s, v23.4s, v24.4s
	orr	v19.16b, v5.16b, v4.16b
	ldp	q0, q5, [sp, #192]              // 32-byte Folded Reload
	smin	v4.4s, v0.4s, v27.4s
	sshll	v0.2d, v17.2s, #0
	smin	v17.4s, v5.4s, v27.4s
	ldp	q3, q5, [sp, #224]              // 32-byte Folded Reload
	smin	v6.4s, v3.4s, v27.4s
	smin	v29.4s, v5.4s, v27.4s
	ldp	q5, q20, [sp, #592]             // 32-byte Folded Reload
	smin	v9.4s, v5.4s, v27.4s
	orr	v5.16b, v1.16b, v18.16b
	orr	v1.16b, v14.16b, v19.16b
	smin	v10.4s, v20.4s, v27.4s
	bic	v20.16b, v26.16b, v0.16b
	bic	v0.16b, v30.16b, v2.16b
	ldp	q3, q2, [sp, #160]              // 32-byte Folded Reload
	cmgt	v18.4s, v23.4s, v29.4s
	stp	q1, q5, [sp, #592]              // 32-byte Folded Spill
	ldr	q1, [sp, #256]                  // 16-byte Folded Reload
	cmgt	v19.4s, v22.4s, v6.4s
	ldr	q30, [sp, #880]                 // 16-byte Folded Reload
	add	v25.4s, v1.4s, v24.4s
	orr	v1.16b, v0.16b, v12.16b
	orr	v0.16b, v20.16b, v21.16b
	add	v16.4s, v3.4s, v24.4s
	add	v3.4s, v2.4s, v24.4s
	add	v2.4s, v15.4s, v24.4s
	stp	q9, q10, [sp, #192]             // 32-byte Folded Spill
	ushll	v26.2d, v18.2s, #0
	ushll	v31.2d, v19.2s, #0
	stp	q1, q0, [sp, #240]              // 32-byte Folded Spill
	orr	v0.16b, v8.16b, v7.16b
	ushll2	v18.2d, v18.4s, #0
	cmgt	v1.4s, v25.4s, v4.4s
	ldp	q23, q24, [sp, #928]            // 32-byte Folded Reload
	cmgt	v7.4s, v16.4s, v4.4s
	cmgt	v16.4s, v13.4s, v9.4s
	cmgt	v2.4s, v2.4s, v10.4s
	str	q0, [sp, #224]                  // 16-byte Folded Spill
	ldr	q0, [sp, #512]                  // 16-byte Folded Reload
	movi	v9.4s, #1
	cmgt	v3.4s, v3.4s, v17.4s
	ushll2	v19.2d, v19.4s, #0
	smin	v13.4s, v0.4s, v27.4s
	ldr	q0, [sp, #640]                  // 16-byte Folded Reload
	ushll	v20.2d, v2.2s, #0
	ushll	v25.2d, v16.2s, #0
	ushll	v22.2d, v7.2s, #0
	ushll2	v2.2d, v2.4s, #0
	smin	v28.4s, v0.4s, v27.4s
	movi	v0.4s, #1
	ushll	v21.2d, v3.2s, #0
	ushll2	v16.2d, v16.4s, #0
	ushll2	v3.2d, v3.4s, #0
	ushll2	v7.2d, v7.4s, #0
	stp	q1, q13, [sp, #160]             // 32-byte Folded Spill
	ldp	q4, q1, [sp, #528]              // 32-byte Folded Reload
	bic	v21.16b, v23.16b, v21.16b
	bic	v22.16b, v30.16b, v22.16b
	str	q28, [sp, #512]                 // 16-byte Folded Spill
	add	v12.4s, v1.4s, v0.4s
	ldr	q1, [sp, #432]                  // 16-byte Folded Reload
	add	v8.4s, v4.4s, v0.4s
	ldr	q4, [sp, #352]                  // 16-byte Folded Reload
	add	v14.4s, v1.4s, v0.4s
	ldr	q0, [sp, #1056]                 // 16-byte Folded Reload
	add	v10.4s, v4.4s, v9.4s
	bic	v20.16b, v0.16b, v20.16b
	ldp	q0, q1, [sp, #992]              // 32-byte Folded Reload
	bic	v26.16b, v0.16b, v26.16b
	bic	v0.16b, v24.16b, v31.16b
	bic	v15.16b, v1.16b, v25.16b
	cmgt	v31.4s, v8.4s, v17.4s
	ldp	q1, q4, [sp, #736]              // 32-byte Folded Reload
	cmgt	v8.4s, v12.4s, v6.4s
	orr	v6.16b, v21.16b, v22.16b
	cmgt	v12.4s, v14.4s, v13.4s
	ldr	q13, [sp, #896]                 // 16-byte Folded Reload
	orr	v5.16b, v26.16b, v0.16b
	smin	v0.4s, v4.4s, v27.4s
	ldr	q4, [sp, #576]                  // 16-byte Folded Reload
	orr	v17.16b, v20.16b, v15.16b
	smin	v25.4s, v1.4s, v27.4s
	add	v20.4s, v4.4s, v9.4s
	ldp	q4, q1, [sp, #384]              // 32-byte Folded Reload
	ushll	v22.2d, v12.2s, #0
	add	v1.4s, v1.4s, v9.4s
	ldr	q26, [sp, #864]                 // 16-byte Folded Reload
	bic	v3.16b, v13.16b, v3.16b
	add	v21.4s, v4.4s, v9.4s
	ldr	q4, [sp, #976]                  // 16-byte Folded Reload
	cmgt	v14.4s, v10.4s, v25.4s
	bic	v7.16b, v26.16b, v7.16b
	stp	q0, q25, [sp, #528]             // 32-byte Folded Spill
	bic	v18.16b, v4.16b, v18.16b
	ldr	q4, [sp, #960]                  // 16-byte Folded Reload
	cmgt	v25.4s, v20.4s, v29.4s
	cmgt	v1.4s, v1.4s, v28.4s
	ushll2	v20.2d, v12.4s, #0
	bic	v19.16b, v4.16b, v19.16b
	ldr	q4, [sp, #1072]                 // 16-byte Folded Reload
	sshll	v10.2d, v14.2s, #0
	cmgt	v21.4s, v21.4s, v0.4s
	bic	v22.16b, v4.16b, v22.16b
	ldr	q4, [sp, #1040]                 // 16-byte Folded Reload
	ushll	v15.2d, v1.2s, #0
	ushll2	v1.2d, v1.4s, #0
	bic	v2.16b, v4.16b, v2.16b
	ldr	q4, [sp, #1024]                 // 16-byte Folded Reload
	bic	v16.16b, v4.16b, v16.16b
	ldr	q4, [sp, #1120]                 // 16-byte Folded Reload
	bic	v10.16b, v4.16b, v10.16b
	ldr	q4, [sp, #1104]                 // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v16.16b
	bic	v15.16b, v4.16b, v15.16b
	orr	v4.16b, v3.16b, v7.16b
	orr	v3.16b, v5.16b, v6.16b
	ldp	q5, q0, [sp, #768]              // 32-byte Folded Reload
	orr	v6.16b, v22.16b, v17.16b
	orr	v7.16b, v18.16b, v19.16b
	sshll2	v18.2d, v14.4s, #0
	sshll	v17.2d, v21.2s, #0
	orr	v16.16b, v10.16b, v15.16b
	sshll2	v21.2d, v21.4s, #0
	smin	v22.4s, v0.4s, v27.4s
	ldr	q0, [sp, #416]                  // 16-byte Folded Reload
	smin	v28.4s, v5.4s, v27.4s
	orr	v5.16b, v6.16b, v3.16b
	bic	v17.16b, v11.16b, v17.16b
	add	v10.4s, v0.4s, v9.4s
	ldr	q0, [sp, #368]                  // 16-byte Folded Reload
	orr	v4.16b, v7.16b, v4.16b
	add	v14.4s, v0.4s, v9.4s
	ldp	q0, q3, [sp, #800]              // 32-byte Folded Reload
	orr	v16.16b, v17.16b, v16.16b
	str	q28, [sp, #576]                 // 16-byte Folded Spill
	smin	v19.4s, v0.4s, v27.4s
	ldr	q0, [sp, #320]                  // 16-byte Folded Reload
	cmgt	v10.4s, v10.4s, v28.4s
	str	q22, [sp, #640]                 // 16-byte Folded Spill
	add	v15.4s, v0.4s, v9.4s
	ldr	q0, [sp, #1360]                 // 16-byte Folded Reload
	cmgt	v14.4s, v14.4s, v22.4s
	ldr	q22, [sp, #160]                 // 16-byte Folded Reload
	bic	v18.16b, v0.16b, v18.16b
	ldr	q0, [sp, #1344]                 // 16-byte Folded Reload
	sshll	v11.2d, v14.2s, #0
	sshll2	v14.2d, v14.4s, #0
	bic	v1.16b, v0.16b, v1.16b
	ldr	q0, [sp, #1088]                 // 16-byte Folded Reload
	bic	v0.16b, v0.16b, v20.16b
	smin	v20.4s, v3.4s, v27.4s
	ldr	q3, [sp, #336]                  // 16-byte Folded Reload
	add	v7.4s, v3.4s, v9.4s
	orr	v3.16b, v18.16b, v1.16b
	cmgt	v18.4s, v15.4s, v19.4s
	orr	v2.16b, v0.16b, v2.16b
	ldr	q0, [sp, #832]                  // 16-byte Folded Reload
	sshll	v15.2d, v10.2s, #0
	stp	q20, q19, [sp, #736]            // 32-byte Folded Spill
	sshll2	v10.2d, v10.4s, #0
	ldr	q1, [sp, #1216]                 // 16-byte Folded Reload
	smin	v6.4s, v0.4s, v27.4s
	ldr	q0, [sp, #304]                  // 16-byte Folded Reload
	cmgt	v7.4s, v7.4s, v20.4s
	bic	v11.16b, v1.16b, v11.16b
	ldr	q1, [sp, #1200]                 // 16-byte Folded Reload
	add	v17.4s, v0.4s, v9.4s
	ldr	q0, [sp, #848]                  // 16-byte Folded Reload
	ldr	q20, [sp, #1136]                // 16-byte Folded Reload
	bic	v15.16b, v1.16b, v15.16b
	orr	v2.16b, v2.16b, v4.16b
	smin	v19.4s, v0.4s, v27.4s
	ldr	q0, [sp, #288]                  // 16-byte Folded Reload
	sshll2	v1.2d, v7.4s, #0
	sshll	v7.2d, v7.2s, #0
	bic	v21.16b, v20.16b, v21.16b
	cmgt	v17.4s, v17.4s, v6.4s
	add	v28.4s, v0.4s, v9.4s
	sshll	v0.2d, v18.2s, #0
	orr	v4.16b, v11.16b, v15.16b
	stp	q6, q19, [sp, #832]             // 32-byte Folded Spill
	ldr	q6, [sp, #1232]                 // 16-byte Folded Reload
	orr	v3.16b, v21.16b, v3.16b
	sshll2	v21.2d, v18.4s, #0
	sshll	v11.2d, v17.2s, #0
	sshll2	v17.2d, v17.4s, #0
	bic	v14.16b, v6.16b, v14.16b
	ldr	q6, [sp, #1184]                 // 16-byte Folded Reload
	cmgt	v28.4s, v28.4s, v19.4s
	ldr	q19, [x10, #224]
	ldr	q18, [sp, #1280]                // 16-byte Folded Reload
	bic	v10.16b, v6.16b, v10.16b
	ldr	q6, [sp, #1152]                 // 16-byte Folded Reload
	str	q19, [sp, #768]                 // 16-byte Folded Spill
	bic	v0.16b, v6.16b, v0.16b
	ldr	q6, [sp, #1264]                 // 16-byte Folded Reload
	bic	v7.16b, v6.16b, v7.16b
	ldr	q6, [sp, #1248]                 // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v16.16b
	orr	v16.16b, v14.16b, v10.16b
	bic	v10.16b, v18.16b, v11.16b
	bic	v1.16b, v6.16b, v1.16b
	sshll2	v11.2d, v28.4s, #0
	sshll	v28.2d, v28.2s, #0
	orr	v4.16b, v7.16b, v4.16b
	ldr	q7, [sp, #1168]                 // 16-byte Folded Reload
	ushll	v14.2d, v31.2s, #0
	orr	v5.16b, v0.16b, v5.16b
	bic	v21.16b, v7.16b, v21.16b
	ldr	q7, [x10, #240]
	orr	v1.16b, v1.16b, v16.16b
	orr	v4.16b, v10.16b, v4.16b
	ushll	v10.2d, v22.2s, #0
	and	x10, x28, x29
	str	q7, [sp, #800]                  // 16-byte Folded Spill
	mvni	v7.4s, #128, lsl #24
	and	x10, x10, x11
	orr	v3.16b, v21.16b, v3.16b
	ldr	x11, [sp, #16]                  // 8-byte Folded Reload
	and	x10, x10, x27
	bic	v10.16b, v30.16b, v10.16b
	and	x10, x10, x14
	cmeq	v16.4s, v19.4s, v7.4s
	ldr	q7, [sp, #1296]                 // 16-byte Folded Reload
	ldr	q19, [sp, #272]                 // 16-byte Folded Reload
	orr	v2.16b, v3.16b, v2.16b
	ldr	x11, [x11, x24]
	bic	v17.16b, v7.16b, v17.16b
	sshll2	v21.2d, v19.4s, #0
	ldr	q19, [sp, #1312]                // 16-byte Folded Reload
	sshll	v29.2d, v16.2s, #0
	orr	v1.16b, v17.16b, v1.16b
	ldr	q17, [sp, #1328]                // 16-byte Folded Reload
	bic	v0.16b, v6.16b, v21.16b
	ldr	q6, [sp, #224]                  // 16-byte Folded Reload
	bic	v29.16b, v18.16b, v29.16b
	mov	v18.16b, v30.16b
	bic	v17.16b, v17.16b, v28.16b
	bic	v28.16b, v19.16b, v11.16b
	bic	v11.16b, v23.16b, v14.16b
	ldp	q19, q15, [sp, #976]            // 32-byte Folded Reload
	ext	v21.16b, v6.16b, v6.16b, #8
	ushll2	v30.2d, v8.4s, #0
	ushll2	v23.2d, v25.4s, #0
	ldr	q14, [sp, #1024]                // 16-byte Folded Reload
	orr	v1.16b, v28.16b, v1.16b
	orr	v3.16b, v17.16b, v4.16b
	ldr	q4, [sp, #240]                  // 16-byte Folded Reload
	ushll	v17.2d, v8.2s, #0
	ushll	v28.2d, v25.2s, #0
	orr	v4.16b, v0.16b, v4.16b
	ldr	q0, [sp, #256]                  // 16-byte Folded Reload
	orr	v21.8b, v6.8b, v21.8b
	orr	v1.16b, v1.16b, v2.16b
	orr	v2.16b, v3.16b, v5.16b
	sshll2	v3.2d, v16.4s, #0
	ushll2	v5.2d, v22.4s, #0
	bic	v16.16b, v24.16b, v17.16b
	bic	v17.16b, v15.16b, v28.16b
	ushll2	v28.2d, v31.4s, #0
	orr	v0.16b, v29.16b, v0.16b
	mov	v6.16b, v13.16b
	bic	v3.16b, v7.16b, v3.16b
	orr	v1.16b, v2.16b, v1.16b
	bic	v23.16b, v19.16b, v23.16b
	bic	v2.16b, v26.16b, v5.16b
	orr	v29.16b, v11.16b, v10.16b
	orr	v17.16b, v17.16b, v16.16b
	bic	v5.16b, v13.16b, v28.16b
	ldr	q13, [sp, #960]                 // 16-byte Folded Reload
	str	q0, [sp, #816]                  // 16-byte Folded Spill
	orr	v3.16b, v3.16b, v4.16b
	ldr	q0, [sp, #688]                  // 16-byte Folded Reload
	fmov	x8, d21
	bic	v28.16b, v13.16b, v30.16b
	ldp	q4, q7, [sp, #192]              // 32-byte Folded Reload
	add	v31.4s, v0.4s, v9.4s
	ldr	q0, [sp, #720]                  // 16-byte Folded Reload
	orr	v12.16b, v5.16b, v2.16b
	str	q3, [sp, #784]                  // 16-byte Folded Spill
	ldp	q5, q3, [sp, #656]              // 32-byte Folded Reload
	add	v8.4s, v0.4s, v9.4s
	orr	v2.16b, v23.16b, v28.16b
	ext	v30.16b, v1.16b, v1.16b, #8
	add	v3.4s, v3.4s, v9.4s
	add	v23.4s, v5.4s, v9.4s
	ldr	q5, [sp, #176]                  // 16-byte Folded Reload
	orr	v22.16b, v17.16b, v29.16b
	cmgt	v4.4s, v31.4s, v4.4s
	ldr	q10, [sp, #1056]                // 16-byte Folded Reload
	ldr	q11, [sp, #1040]                // 16-byte Folded Reload
	ldr	q16, [sp, #1072]                // 16-byte Folded Reload
	and	x11, x11, x8
	cmgt	v21.4s, v8.4s, v7.4s
	orr	v1.8b, v1.8b, v30.8b
	mov	v0.16b, v26.16b
	cmgt	v3.4s, v3.4s, v5.4s
	ldr	q5, [sp, #704]                  // 16-byte Folded Reload
	ushll2	v24.2d, v4.4s, #0
	ushll	v4.2d, v4.2s, #0
	ldr	q17, [sp, #1120]                // 16-byte Folded Reload
	add	v29.4s, v5.4s, v9.4s
	ldp	q7, q5, [sp, #544]              // 32-byte Folded Reload
	ushll2	v28.2d, v21.4s, #0
	ushll	v21.2d, v21.2s, #0
	fmov	x12, d1
	ushll	v27.2d, v3.2s, #0
	bic	v24.16b, v14.16b, v24.16b
	add	v30.4s, v5.4s, v9.4s
	ldp	q5, q1, [sp, #512]              // 32-byte Folded Reload
	ushll2	v3.2d, v3.4s, #0
	bic	v21.16b, v10.16b, v21.16b
	cmgt	v25.4s, v29.4s, v7.4s
	bic	v28.16b, v11.16b, v28.16b
	cmgt	v23.4s, v23.4s, v5.4s
	ldr	q5, [sp, #1008]                 // 16-byte Folded Reload
	and	x8, x10, x12
	and	x8, x8, x11
	bic	v4.16b, v5.16b, v4.16b
	cmgt	v7.4s, v30.4s, v1.4s
	ldr	q1, [sp, #1344]                 // 16-byte Folded Reload
	ushll2	v29.2d, v23.4s, #0
	sshll2	v31.2d, v25.4s, #0
	orr	v24.16b, v28.16b, v24.16b
	dup	v28.2d, x8
	ushll	v23.2d, v23.2s, #0
	sshll	v25.2d, v25.2s, #0
	orr	v4.16b, v21.16b, v4.16b
	bic	v21.16b, v16.16b, v27.16b
	ldr	x8, [sp, #40]                   // 8-byte Folded Reload
	bic	v26.16b, v1.16b, v29.16b
	ldr	q1, [sp, #1360]                 // 16-byte Folded Reload
	sshll2	v29.2d, v7.4s, #0
	and	v30.16b, v28.16b, v0.16b
	ldr	q0, [sp, #448]                  // 16-byte Folded Reload
	bic	v25.16b, v17.16b, v25.16b
	bic	v27.16b, v1.16b, v31.16b
	orr	v4.16b, v21.16b, v4.16b
	and	v21.16b, v28.16b, v18.16b
	ldr	q18, [sp, #1088]                // 16-byte Folded Reload
	add	v31.4s, v0.4s, v9.4s
	orr	v1.16b, v2.16b, v12.16b
	and	v10.16b, v28.16b, v10.16b
	and	v11.16b, v28.16b, v11.16b
	ldr	x8, [x8, x24]
	bic	v8.16b, v18.16b, v3.16b
	orr	v26.16b, v27.16b, v26.16b
	bic	v27.16b, v20.16b, v29.16b
	orr	v0.16b, v4.16b, v22.16b
	ldr	q3, [sp, #1104]                 // 16-byte Folded Reload
	cmeq	v29.2d, v30.2d, #0
	cmeq	v21.2d, v21.2d, #0
	and	v30.16b, v28.16b, v6.16b
	bic	v23.16b, v3.16b, v23.16b
	stp	q1, q0, [sp, #704]              // 32-byte Folded Spill
	orr	v1.16b, v8.16b, v24.16b
	orr	v0.16b, v27.16b, v26.16b
	and	v26.16b, v28.16b, v15.16b
	and	v27.16b, v28.16b, v19.16b
	cmeq	v4.2d, v30.2d, #0
	orr	v20.16b, v25.16b, v23.16b
	and	v30.16b, v28.16b, v14.16b
	stp	q1, q0, [sp, #672]              // 32-byte Folded Spill
	ldp	q0, q1, [sp, #928]              // 32-byte Folded Reload
	cmeq	v26.2d, v26.2d, #0
	cmeq	v22.2d, v30.2d, #0
	and	v2.16b, v28.16b, v0.16b
	uzp1	v0.4s, v21.4s, v29.4s
	and	v21.16b, v28.16b, v13.16b
	and	v25.16b, v28.16b, v1.16b
	cmeq	v13.2d, v27.2d, #0
	and	v29.16b, v28.16b, v5.16b
	ldr	q1, [sp, #576]                  // 16-byte Folded Reload
	movi	v5.4s, #2
	ldr	q27, [sp, #1168]                // 16-byte Folded Reload
	cmeq	v2.2d, v2.2d, #0
	cmeq	v21.2d, v21.2d, #0
	cmeq	v25.2d, v25.2d, #0
	str	q0, [sp, #656]                  // 16-byte Folded Spill
	uzp1	v23.4s, v26.4s, v13.4s
	cmeq	v30.2d, v29.2d, #0
	cmgt	v8.4s, v31.4s, v1.4s
	movi	v1.4s, #3
	uzp1	v6.4s, v2.4s, v4.4s
	cmeq	v2.2d, v11.2d, #0
	cmeq	v4.2d, v10.2d, #0
	uzp1	v24.4s, v25.4s, v21.4s
	mov	v21.16b, v0.16b
	ldr	q0, [sp, #464]                  // 16-byte Folded Reload
	uzp1	v19.4s, v30.4s, v22.4s
	and	v10.16b, v28.16b, v3.16b
	ldr	q3, [sp, #1344]                 // 16-byte Folded Reload
	add	v31.4s, v0.4s, v9.4s
	sshll	v0.2d, v7.2s, #0
	uzp1	v7.4s, v4.4s, v2.4s
	and	v2.16b, v28.16b, v16.16b
	and	v4.16b, v28.16b, v18.16b
	stp	q23, q6, [sp, #528]             // 32-byte Folded Spill
	mov	v30.16b, v6.16b
	ldr	q6, [sp, #912]                  // 16-byte Folded Reload
	and	v11.16b, v28.16b, v3.16b
	mov	v13.16b, v24.16b
	cmeq	v10.2d, v10.2d, #0
	mov	v14.16b, v23.16b
	cmeq	v4.2d, v4.2d, #0
	cmeq	v2.2d, v2.2d, #0
	bic	v3.16b, v6.16b, v0.16b
	ldr	q0, [sp, #640]                  // 16-byte Folded Reload
	stp	q7, q19, [sp, #560]             // 32-byte Folded Spill
	cmeq	v11.2d, v11.2d, #0
	bsl	v13.16b, v1.16b, v5.16b
	mov	v15.16b, v19.16b
	bsl	v14.16b, v1.16b, v5.16b
	cmgt	v12.4s, v31.4s, v0.4s
	mov	v0.16b, v7.16b
	uzp1	v7.4s, v2.4s, v4.4s
	uzp1	v18.4s, v10.4s, v11.4s
	and	v11.16b, v28.16b, v6.16b
	ldr	q6, [sp, #1136]                 // 16-byte Folded Reload
	bsl	v15.16b, v1.16b, v5.16b
	ldr	q16, [sp, #1360]                // 16-byte Folded Reload
	bsl	v0.16b, v1.16b, v5.16b
	str	q13, [sp, #1920]
	and	v13.16b, v28.16b, v6.16b
	mov	v10.16b, v7.16b
	ldp	q6, q2, [sp, #480]              // 32-byte Folded Reload
	orr	v31.16b, v3.16b, v20.16b
	add	v3.4s, v2.4s, v9.4s
	sshll	v2.2d, v8.2s, #0
	sshll	v4.2d, v12.2s, #0
	str	q14, [sp, #1936]
	add	v14.4s, v6.4s, v9.4s
	ldr	q6, [sp, #1216]                 // 16-byte Folded Reload
	bsl	v10.16b, v1.16b, v5.16b
	str	q0, [sp, #1968]
	and	v0.16b, v28.16b, v17.16b
	and	v17.16b, v28.16b, v16.16b
	ldr	q16, [sp, #1200]                // 16-byte Folded Reload
	ldr	q26, [sp, #1152]                // 16-byte Folded Reload
	str	q15, [sp, #1952]
	mov	v15.16b, v18.16b
	bic	v4.16b, v6.16b, v4.16b
	bic	v2.16b, v16.16b, v2.16b
	cmeq	v22.2d, v13.2d, #0
	cmeq	v11.2d, v11.2d, #0
	str	q10, [sp, #1984]
	and	v10.16b, v28.16b, v26.16b
	and	v13.16b, v28.16b, v27.16b
	str	q7, [sp, #640]                  // 16-byte Folded Spill
	bsl	v15.16b, v1.16b, v5.16b
	cmeq	v17.2d, v17.2d, #0
	cmeq	v0.2d, v0.2d, #0
	orr	v29.16b, v4.16b, v2.16b
	ldp	q2, q7, [sp, #736]              // 32-byte Folded Reload
	cmeq	v19.2d, v10.2d, #0
	and	v10.16b, v28.16b, v16.16b
	ldr	q16, [sp, #1184]                // 16-byte Folded Reload
	bsl	v30.16b, v1.16b, v5.16b
	uzp1	v4.4s, v11.4s, v22.4s
	ldr	q23, [sp, #1280]                // 16-byte Folded Reload
	ldr	q22, [sp, #1296]                // 16-byte Folded Reload
	stp	q18, q24, [sp, #496]            // 32-byte Folded Spill
	cmgt	v25.4s, v3.4s, v7.4s
	cmgt	v24.4s, v14.4s, v2.4s
	cmeq	v2.2d, v13.2d, #0
	and	v11.16b, v28.16b, v16.16b
	and	v13.16b, v28.16b, v6.16b
	ldr	q18, [sp, #1232]                // 16-byte Folded Reload
	ldr	q6, [sp, #1248]                 // 16-byte Folded Reload
	ldr	q7, [sp, #1264]                 // 16-byte Folded Reload
	bsl	v21.16b, v1.16b, v5.16b
	uzp1	v17.4s, v0.4s, v17.4s
	and	v20.16b, v28.16b, v23.16b
	and	v0.16b, v28.16b, v22.16b
	str	q15, [sp, #2000]
	and	v14.16b, v28.16b, v18.16b
	and	v15.16b, v28.16b, v6.16b
	and	v3.16b, v28.16b, v7.16b
	str	q30, [sp, #1904]
	uzp1	v30.4s, v19.4s, v2.4s
	cmeq	v2.2d, v11.2d, #0
	cmeq	v10.2d, v10.2d, #0
	cmeq	v0.2d, v0.2d, #0
	cmeq	v20.2d, v20.2d, #0
	str	q21, [sp, #1888]
	cmeq	v11.2d, v14.2d, #0
	cmeq	v13.2d, v13.2d, #0
	cmeq	v14.2d, v15.2d, #0
	cmeq	v3.2d, v3.2d, #0
	ldr	q21, [sp, #1328]                // 16-byte Folded Reload
	ldr	q19, [sp, #1312]                // 16-byte Folded Reload
	uzp1	v10.4s, v10.4s, v2.4s
	stp	q17, q4, [sp, #736]             // 32-byte Folded Spill
	sshll2	v12.2d, v12.4s, #0
	and	v2.16b, v28.16b, v21.16b
	and	v15.16b, v28.16b, v19.16b
	uzp1	v28.4s, v20.4s, v0.4s
	mov	v0.16b, v17.16b
	uzp1	v11.4s, v13.4s, v11.4s
	sshll2	v13.2d, v8.4s, #0
	uzp1	v8.4s, v3.4s, v14.4s
	ldr	q3, [sp, #768]                  // 16-byte Folded Reload
	mov	v20.16b, v4.16b
	cmeq	v17.2d, v15.2d, #0
	cmeq	v2.2d, v2.2d, #0
	bic	v12.16b, v18.16b, v12.16b
	bsl	v0.16b, v1.16b, v5.16b
	add	v15.4s, v3.4s, v9.4s
	mov	v3.16b, v10.16b
	bsl	v20.16b, v1.16b, v5.16b
	bic	v13.16b, v16.16b, v13.16b
	mov	v14.16b, v30.16b
	uzp1	v17.4s, v2.4s, v17.4s
	sshll2	v18.2d, v24.4s, #0
	ldr	q16, [sp, #832]                 // 16-byte Folded Reload
	bsl	v3.16b, v1.16b, v5.16b
	sshll	v4.2d, v24.2s, #0
	str	q0, [sp, #2016]
	mov	v0.16b, v11.16b
	orr	v2.16b, v12.16b, v13.16b
	str	q20, [sp, #2032]
	mov	v20.16b, v8.16b
	cmgt	v12.4s, v15.4s, v16.4s
	mov	v13.16b, v17.16b
	ldr	q16, [sp, #800]                 // 16-byte Folded Reload
	bsl	v14.16b, v1.16b, v5.16b
	bsl	v0.16b, v1.16b, v5.16b
	str	q3, [sp, #2064]
	mov	v3.16b, v28.16b
	bsl	v20.16b, v1.16b, v5.16b
	bic	v18.16b, v6.16b, v18.16b
	bic	v4.16b, v7.16b, v4.16b
	bsl	v13.16b, v1.16b, v5.16b
	ldr	q7, [sp, #848]                  // 16-byte Folded Reload
	ldr	q6, [sp, #704]                  // 16-byte Folded Reload
	bsl	v3.16b, v1.16b, v5.16b
	mvni	v5.4s, #128, lsl #24
	str	q14, [sp, #2048]
	str	q0, [sp, #2080]
	add	v0.4s, v16.4s, v9.4s
	orr	v2.16b, v18.16b, v2.16b
	str	q20, [sp, #2096]
	sshll	v20.2d, v25.2s, #0
	sshll2	v9.2d, v12.4s, #0
	cmeq	v18.4s, v16.4s, v5.4s
	sshll2	v5.2d, v25.4s, #0
	ldr	q16, [sp, #672]                 // 16-byte Folded Reload
	str	q3, [sp, #2112]
	sshll	v3.2d, v12.2s, #0
	orr	v4.16b, v4.16b, v29.16b
	cmgt	v0.4s, v0.4s, v7.4s
	orr	v24.16b, v16.16b, v6.16b
	ldr	q6, [sp, #688]                  // 16-byte Folded Reload
	bic	v5.16b, v27.16b, v5.16b
	bic	v7.16b, v26.16b, v20.16b
	sshll2	v20.2d, v18.4s, #0
	sshll	v18.2d, v18.2s, #0
	bic	v3.16b, v23.16b, v3.16b
	bic	v9.16b, v22.16b, v9.16b
	sshll2	v12.2d, v0.4s, #0
	sshll	v0.2d, v0.2s, #0
	str	q13, [sp, #2128]
	orr	v5.16b, v5.16b, v6.16b
	ldr	q6, [sp, #656]                  // 16-byte Folded Reload
	bic	v20.16b, v19.16b, v20.16b
	orr	v3.16b, v3.16b, v4.16b
	bic	v4.16b, v21.16b, v18.16b
	orr	v7.16b, v7.16b, v31.16b
	bic	v18.16b, v19.16b, v12.16b
	mov	v16.16b, v6.16b
	ldr	q6, [sp, #624]                  // 16-byte Folded Reload
	ldr	q19, [sp, #592]                 // 16-byte Folded Reload
	movi	v31.4s, #4
	bic	v0.16b, v21.16b, v0.16b
	orr	v2.16b, v9.16b, v2.16b
	orr	v5.16b, v5.16b, v24.16b
	orr	v23.16b, v19.16b, v6.16b
	ldr	q6, [sp, #784]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v3.16b
	orr	v20.16b, v20.16b, v6.16b
	ldr	q6, [sp, #544]                  // 16-byte Folded Reload
	bsl	v16.16b, v31.16b, v1.16b
	orr	v2.16b, v18.16b, v2.16b
	mov	v29.16b, v6.16b
	ldr	q6, [sp, #816]                  // 16-byte Folded Reload
	orr	v18.16b, v20.16b, v23.16b
	orr	v4.16b, v4.16b, v6.16b
	ldr	q6, [sp, #720]                  // 16-byte Folded Reload
	str	q16, [sp, #1632]
	orr	v2.16b, v2.16b, v5.16b
	ldr	q5, [sp, #576]                  // 16-byte Folded Reload
	bsl	v29.16b, v31.16b, v1.16b
	orr	v7.16b, v7.16b, v6.16b
	ldp	q3, q6, [sp, #512]              // 32-byte Folded Reload
	bsl	v5.16b, v31.16b, v1.16b
	mov	v16.16b, v6.16b
	ldr	q6, [sp, #608]                  // 16-byte Folded Reload
	bsl	v3.16b, v31.16b, v1.16b
	orr	v0.16b, v0.16b, v7.16b
	str	q29, [sp, #1648]
	orr	v4.16b, v4.16b, v6.16b
	ldr	q6, [sp, #640]                  // 16-byte Folded Reload
	str	q5, [sp, #1696]
	ldr	q5, [sp, #736]                  // 16-byte Folded Reload
	bsl	v16.16b, v31.16b, v1.16b
	mov	v7.16b, v6.16b
	orr	v0.16b, v0.16b, v2.16b
	ldr	q2, [sp, #496]                  // 16-byte Folded Reload
	str	q3, [sp, #1664]
	ldr	q3, [sp, #560]                  // 16-byte Folded Reload
	orr	v4.16b, v4.16b, v18.16b
	bsl	v2.16b, v31.16b, v1.16b
	bsl	v5.16b, v31.16b, v1.16b
	bsl	v3.16b, v31.16b, v1.16b
	bsl	v7.16b, v31.16b, v1.16b
	str	q16, [sp, #1680]
	ext	v6.16b, v4.16b, v4.16b, #8
	str	q2, [sp, #1744]
	mov	v2.16b, v30.16b
	str	q3, [sp, #1712]
	ldr	q3, [sp, #752]                  // 16-byte Folded Reload
	str	q7, [sp, #1728]
	ext	v7.16b, v0.16b, v0.16b, #8
	orr	v4.8b, v4.8b, v6.8b
	bsl	v3.16b, v31.16b, v1.16b
	bsl	v2.16b, v31.16b, v1.16b
	str	q5, [sp, #1760]
	mov	v5.16b, v10.16b
	mov	v6.16b, v8.16b
	fmov	x12, d4
	orr	v0.8b, v0.8b, v7.8b
	str	q3, [sp, #1776]
	mov	v3.16b, v11.16b
	bsl	v5.16b, v31.16b, v1.16b
	str	q2, [sp, #1792]
	mov	v2.16b, v28.16b
	bsl	v6.16b, v31.16b, v1.16b
	fmov	x13, d0
	and	x12, x8, x12
	bsl	v3.16b, v31.16b, v1.16b
	bsl	v2.16b, v31.16b, v1.16b
	bit	v1.16b, v31.16b, v17.16b
	str	q5, [sp, #1808]
	and	x8, x13, x25
	str	q6, [sp, #1840]
	and	x8, x8, x12
	and	x13, x8, x10
	str	q3, [sp, #1824]
	str	q2, [sp, #1856]
	str	q1, [sp, #1872]
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x8, x17, x26
	tst	x8, x13
	lsl	x8, x26, #2
	add	x26, x26, #1
	csel	x14, x18, x19, eq
	cmp	x26, #64
	ldr	w14, [x14, x8]
	str	w14, [x20, x8]
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	and	x8, x11, x10
	ldp	x11, x10, [sp, #24]             // 16-byte Folded Reload
	ldr	q0, [sp, #1376]
	ldr	q1, [sp, #1392]
	and	x8, x8, x12
	ldr	q2, [sp, #1408]
	add	x23, x23, #256
	add	x22, x22, #256
	add	x10, x10, x16, lsl #2
	str	x8, [x11, x9, lsl #3]
	add	x9, x9, #1
	lsl	x16, x9, #6
	add	x21, x21, #256
	stp	q0, q1, [x10]
	ldr	q0, [sp, #1424]
	ldr	q1, [sp, #1440]
	cmp	x16, x7
	stp	q2, q0, [x10, #32]
	ldr	q0, [sp, #1456]
	ldr	q2, [sp, #1472]
	stp	q1, q0, [x10, #64]
	ldr	q0, [sp, #1488]
	ldr	q1, [sp, #1504]
	stp	q2, q0, [x10, #96]
	ldr	q0, [sp, #1520]
	ldr	q2, [sp, #1536]
	stp	q1, q0, [x10, #128]
	ldr	q0, [sp, #1552]
	ldr	q1, [sp, #1568]
	stp	q2, q0, [x10, #160]
	ldr	q0, [sp, #1584]
	ldr	q2, [sp, #1600]
	stp	q1, q0, [x10, #192]
	ldr	q0, [sp, #1616]
	stp	q2, q0, [x10, #224]
	b.lt	.LBB0_2
.LBB0_9:
	add	sp, sp, #2400
	ldp	x20, x19, [sp, #144]            // 16-byte Folded Reload
	ldp	x22, x21, [sp, #128]            // 16-byte Folded Reload
	ldp	x24, x23, [sp, #112]            // 16-byte Folded Reload
	ldp	x26, x25, [sp, #96]             // 16-byte Folded Reload
	ldp	x28, x27, [sp, #80]             // 16-byte Folded Reload
	ldp	x29, x30, [sp, #64]             // 16-byte Folded Reload
	ldp	d9, d8, [sp, #48]               // 16-byte Folded Reload
	ldp	d11, d10, [sp, #32]             // 16-byte Folded Reload
	ldp	d13, d12, [sp, #16]             // 16-byte Folded Reload
	ldp	d15, d14, [sp], #160            // 16-byte Folded Reload
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
