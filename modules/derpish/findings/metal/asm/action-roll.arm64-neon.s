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
	sub	sp, sp, #2384
	str	x7, [sp, #40]                   // 8-byte Folded Spill
	ldr	x7, [sp, #2560]
	cmp	x7, #1
	b.lt	.LBB0_9
// %bb.1:
	ldr	x10, [sp, #2584]
	ldr	x8, [sp, #2576]
	adrp	x11, .LCPI0_1
	adrp	x12, .LCPI0_31
	mov	x16, xzr
	mov	x9, xzr
	stp	x8, x10, [sp, #24]              // 16-byte Folded Spill
	ldr	x10, [sp, #2552]
	ldr	x8, [sp, #2544]
	add	x15, sp, #2128
	mov	w17, #1                         // =0x1
	add	x18, sp, #1616
	stp	x8, x10, [sp, #8]               // 16-byte Folded Spill
	adrp	x10, .LCPI0_0
	add	x19, sp, #1872
	ldr	q0, [x10, :lo12:.LCPI0_0]
	adrp	x10, .LCPI0_2
	add	x20, sp, #1360
	mov	x21, x4
	mov	x22, x0
	mov	x23, x2
	str	q0, [sp, #1280]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_1]
	adrp	x11, .LCPI0_4
	str	q0, [sp, #1264]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_2]
	adrp	x10, .LCPI0_3
	str	q0, [sp, #1248]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_3]
	adrp	x10, .LCPI0_5
	str	q0, [sp, #1232]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_4]
	adrp	x11, .LCPI0_7
	str	q0, [sp, #1008]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_5]
	adrp	x10, .LCPI0_6
	str	q0, [sp, #992]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_6]
	adrp	x10, .LCPI0_8
	str	q0, [sp, #976]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_7]
	adrp	x11, .LCPI0_10
	str	q0, [sp, #1216]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_8]
	adrp	x10, .LCPI0_9
	str	q0, [sp, #1200]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_9]
	adrp	x10, .LCPI0_11
	str	q0, [sp, #960]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_10]
	adrp	x11, .LCPI0_13
	str	q0, [sp, #944]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_11]
	adrp	x10, .LCPI0_12
	str	q0, [sp, #1344]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_12]
	adrp	x10, .LCPI0_14
	str	q0, [sp, #1184]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_13]
	adrp	x11, .LCPI0_16
	str	q0, [sp, #1168]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_14]
	adrp	x10, .LCPI0_15
	str	q0, [sp, #1152]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_15]
	adrp	x10, .LCPI0_17
	str	q0, [sp, #1136]                 // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_16]
	adrp	x11, .LCPI0_19
	str	q0, [sp, #1328]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_17]
	adrp	x10, .LCPI0_18
	str	q0, [sp, #1120]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_18]
	adrp	x10, .LCPI0_20
	str	q0, [sp, #928]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_19]
	adrp	x11, .LCPI0_22
	str	q0, [sp, #1312]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_20]
	adrp	x10, .LCPI0_21
	str	q0, [sp, #1296]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_21]
	adrp	x10, .LCPI0_23
	str	q0, [sp, #912]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_22]
	adrp	x11, .LCPI0_25
	str	q0, [sp, #1104]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_23]
	adrp	x10, .LCPI0_24
	str	q0, [sp, #1088]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_24]
	adrp	x10, .LCPI0_26
	str	q0, [sp, #896]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_25]
	adrp	x11, .LCPI0_28
	str	q0, [sp, #1072]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_26]
	adrp	x10, .LCPI0_27
	str	q0, [sp, #880]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_27]
	adrp	x10, .LCPI0_29
	str	q0, [sp, #864]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_28]
	adrp	x11, .LCPI0_30
	str	q0, [sp, #1056]                 // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_29]
	str	q0, [sp, #848]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_30]
	str	q0, [sp, #832]                  // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_31]
	str	q0, [sp, #1040]                 // 16-byte Folded Spill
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
	ldp	q0, q4, [x12]
	cmp	x10, #63
	ldp	q2, q3, [x13]
	mov	x26, xzr
	ldp	q5, q7, [x12, #32]
	mov	x14, xzr
	ldp	q17, q18, [x13, #192]
	csinv	x25, x25, xzr, le
	add	v0.4s, v0.4s, v2.4s
	ldp	q2, q6, [x13, #32]
	add	v3.4s, v4.4s, v3.4s
	ldp	q4, q16, [x12, #64]
	ldp	q19, q20, [x12, #192]
	add	v2.4s, v5.4s, v2.4s
	add	v5.4s, v7.4s, v6.4s
	ldp	q6, q7, [x13, #64]
	str	q0, [sp, #2128]
	str	q3, [sp, #2144]
	add	v0.4s, v4.4s, v6.4s
	add	v3.4s, v16.4s, v7.4s
	str	q2, [sp, #2160]
	str	q5, [sp, #2176]
	ldp	q2, q4, [x13, #96]
	ldp	q5, q6, [x12, #96]
	str	q0, [sp, #2192]
	ldp	q7, q0, [x13, #128]
	str	q3, [sp, #2208]
	ldp	q16, q3, [x12, #128]
	add	v2.4s, v5.4s, v2.4s
	add	v4.4s, v6.4s, v4.4s
	add	v5.4s, v16.4s, v7.4s
	add	v0.4s, v3.4s, v0.4s
	ldp	q3, q6, [x13, #160]
	ldp	q7, q16, [x12, #160]
	str	q4, [sp, #2240]
	str	q2, [sp, #2224]
	add	v2.4s, v19.4s, v17.4s
	str	q5, [sp, #2256]
	add	v6.4s, v16.4s, v6.4s
	ldp	q5, q16, [x13, #224]
	str	q0, [sp, #2272]
	ldp	q4, q0, [x12, #224]
	add	v3.4s, v7.4s, v3.4s
	add	v7.4s, v20.4s, v18.4s
	add	x12, x4, x16, lsl #2
	str	q2, [sp, #2320]
	add	v4.4s, v4.4s, v5.4s
	add	v0.4s, v0.4s, v16.4s
	str	q6, [sp, #2304]
	str	q3, [sp, #2288]
	str	q7, [sp, #2336]
	str	q4, [sp, #2352]
	str	q0, [sp, #2368]
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x8, x26, #2
	ldr	w10, [x15, x8]
	ldr	w8, [x21, x8]
	cmn	w10, w8
	cset	w8, vc
	lsl	x8, x8, x26
	add	x26, x26, #1
	cmp	x26, #64
	orr	x14, x8, x14
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q2, q0, [x12, #224]
	add	x10, x6, x11
	ldr	q3, [sp, #2368]
	ldr	q4, [sp, #2352]
	mov	x26, xzr
	ldp	q6, q5, [x12, #192]
	ldr	q7, [sp, #2336]
	add	v1.4s, v0.4s, v3.4s
	add	v0.4s, v2.4s, v4.4s
	ldr	q16, [sp, #2320]
	ldp	q18, q17, [x12, #160]
	ldr	q19, [sp, #2304]
	ldr	q20, [sp, #2288]
	ldr	q4, [sp, #2272]
	ldp	q31, q21, [sp, #880]            // 32-byte Folded Reload
	ldr	q14, [sp, #1088]                // 16-byte Folded Reload
	ldr	q12, [sp, #864]                 // 16-byte Folded Reload
	ldr	q8, [sp, #1072]                 // 16-byte Folded Reload
	mov	v15.16b, v21.16b
	stp	q0, q1, [sp, #784]              // 32-byte Folded Spill
	add	v0.4s, v5.4s, v7.4s
	add	v1.4s, v6.4s, v16.4s
	ldr	q5, [sp, #2256]
	ldr	q6, [sp, #2240]
	ldr	q29, [sp, #1040]                // 16-byte Folded Reload
	ldr	q10, [sp, #912]                 // 16-byte Folded Reload
	ldr	q9, [sp, #1104]                 // 16-byte Folded Reload
	ldr	q28, [sp, #2128]
	ldr	x8, [sp, #8]                    // 8-byte Folded Reload
	str	q0, [sp, #736]                  // 16-byte Folded Spill
	add	v0.4s, v17.4s, v19.4s
	ldr	q17, [sp, #2224]
	add	x11, x8, x11
	ldr	q19, [sp, #2192]
	ldp	q16, q7, [x12, #96]
	ldp	q22, q25, [x10, #96]
	stp	q1, q0, [sp, #688]              // 32-byte Folded Spill
	add	v0.4s, v18.4s, v20.4s
	mvni	v1.4s, #128, lsl #24
	ldp	q18, q3, [x10, #64]
	str	q22, [sp, #608]                 // 16-byte Folded Spill
	ldp	q11, q30, [sp, #832]            // 32-byte Folded Reload
	str	q0, [sp, #768]                  // 16-byte Folded Spill
	ldp	q2, q0, [x12, #128]
	str	q18, [sp, #640]                 // 16-byte Folded Spill
	str	q3, [sp, #672]                  // 16-byte Folded Spill
	cmeq	v3.4s, v3.4s, v1.4s
	add	v0.4s, v0.4s, v4.4s
	add	v4.4s, v2.4s, v5.4s
	ushll	v2.2d, v3.2s, #0
	ushll2	v3.2d, v3.4s, #0
	stp	q0, q25, [sp, #544]             // 32-byte Folded Spill
	add	v0.4s, v7.4s, v6.4s
	ldr	q7, [sp, #2208]
	stp	q4, q0, [sp, #512]              // 32-byte Folded Spill
	add	v0.4s, v16.4s, v17.4s
	ldp	q17, q6, [x10]
	ldp	q5, q4, [x10, #32]
	stp	q6, q0, [sp, #480]              // 32-byte Folded Spill
	cmeq	v0.4s, v18.4s, v1.4s
	cmeq	v6.4s, v6.4s, v1.4s
	ldp	q18, q16, [x12, #64]
	stp	q5, q4, [sp, #576]              // 32-byte Folded Spill
	cmeq	v4.4s, v4.4s, v1.4s
	str	q17, [sp, #448]                 // 16-byte Folded Spill
	cmeq	v5.4s, v5.4s, v1.4s
	cmeq	v17.4s, v17.4s, v1.4s
	add	v7.4s, v16.4s, v7.4s
	add	v18.4s, v18.4s, v19.4s
	ushll	v19.2d, v6.2s, #0
	ushll	v16.2d, v4.2s, #0
	ushll2	v4.2d, v4.4s, #0
	ushll2	v6.2d, v6.4s, #0
	ushll	v20.2d, v17.2s, #0
	ushll2	v17.2d, v17.4s, #0
	stp	q18, q7, [sp, #416]             // 32-byte Folded Spill
	ushll	v7.2d, v0.2s, #0
	bic	v16.16b, v21.16b, v16.16b
	ldr	q18, [sp, #1296]                // 16-byte Folded Reload
	cmeq	v21.4s, v22.4s, v1.4s
	ldr	q22, [sp, #1056]                // 16-byte Folded Reload
	bic	v20.16b, v11.16b, v20.16b
	bic	v4.16b, v8.16b, v4.16b
	bic	v2.16b, v18.16b, v2.16b
	ushll	v18.2d, v5.2s, #0
	bic	v7.16b, v14.16b, v7.16b
	bic	v19.16b, v22.16b, v19.16b
	ldp	q22, q23, [x10, #128]
	ushll2	v5.2d, v5.4s, #0
	ushll	v24.2d, v21.2s, #0
	bic	v6.16b, v30.16b, v6.16b
	bic	v18.16b, v12.16b, v18.16b
	orr	v2.16b, v2.16b, v7.16b
	ldr	q7, [sp, #1312]                 // 16-byte Folded Reload
	str	q22, [sp, #656]                 // 16-byte Folded Spill
	cmeq	v22.4s, v22.4s, v1.4s
	orr	v19.16b, v19.16b, v20.16b
	bic	v5.16b, v31.16b, v5.16b
	bic	v17.16b, v29.16b, v17.16b
	bic	v7.16b, v7.16b, v24.16b
	orr	v16.16b, v16.16b, v18.16b
	ushll2	v0.2d, v0.4s, #0
	cmeq	v20.4s, v25.4s, v1.4s
	sshll	v18.2d, v22.2s, #0
	ldr	q1, [sp, #1136]                 // 16-byte Folded Reload
	ldr	q24, [sp, #2160]
	orr	v6.16b, v6.16b, v17.16b
	orr	v4.16b, v4.16b, v5.16b
	orr	v7.16b, v7.16b, v2.16b
	orr	v5.16b, v16.16b, v19.16b
	bic	v2.16b, v10.16b, v3.16b
	bic	v3.16b, v9.16b, v0.16b
	bic	v17.16b, v1.16b, v18.16b
	ushll	v0.2d, v20.2s, #0
	sshll2	v16.2d, v22.4s, #0
	ldp	q19, q18, [x12, #32]
	ldr	q22, [sp, #2176]
	ldr	q1, [sp, #1328]                 // 16-byte Folded Reload
	ldr	q25, [sp, #2144]
	orr	v2.16b, v2.16b, v3.16b
	str	q23, [sp, #624]                 // 16-byte Folded Spill
	bic	v27.16b, v1.16b, v0.16b
	add	v1.4s, v18.4s, v22.4s
	ldp	q0, q26, [x12]
	ldp	q18, q22, [x11, #32]
	orr	v3.16b, v17.16b, v27.16b
	str	q1, [sp, #384]                  // 16-byte Folded Spill
	add	v1.4s, v19.4s, v24.4s
	add	v0.4s, v0.4s, v28.4s
	stp	q22, q18, [sp, #336]            // 32-byte Folded Spill
	str	q1, [sp, #368]                  // 16-byte Folded Spill
	add	v1.4s, v26.4s, v25.4s
	stp	q0, q1, [sp, #48]               // 32-byte Folded Spill
	orr	v1.16b, v7.16b, v5.16b
	orr	v0.16b, v4.16b, v6.16b
	ldp	q7, q17, [x10, #160]
	ushll2	v6.2d, v21.4s, #0
	ushll2	v5.2d, v20.4s, #0
	ldp	q19, q20, [x11]
	str	q1, [sp, #720]                  // 16-byte Folded Spill
	ldr	q1, [sp, #1152]                 // 16-byte Folded Reload
	str	q7, [sp, #752]                  // 16-byte Folded Spill
	bic	v4.16b, v1.16b, v16.16b
	mvni	v1.4s, #128, lsl #24
	str	q17, [sp, #1024]                // 16-byte Folded Spill
	str	q20, [sp, #256]                 // 16-byte Folded Spill
	cmeq	v16.4s, v23.4s, v1.4s
	cmeq	v23.4s, v7.4s, v1.4s
	ldr	q7, [sp, #928]                  // 16-byte Folded Reload
	cmeq	v21.4s, v18.4s, v1.4s
	ldr	q18, [sp, #1120]                // 16-byte Folded Reload
	cmeq	v22.4s, v22.4s, v1.4s
	bic	v6.16b, v7.16b, v6.16b
	mov	v13.16b, v7.16b
	ldr	q7, [sp, #1184]                 // 16-byte Folded Reload
	sshll	v17.2d, v16.2s, #0
	bic	v5.16b, v18.16b, v5.16b
	sshll2	v16.2d, v16.4s, #0
	stp	q23, q19, [sp, #304]            // 32-byte Folded Spill
	sshll	v24.2d, v23.2s, #0
	ldr	q23, [sp, #1168]                // 16-byte Folded Reload
	orr	v2.16b, v6.16b, v2.16b
	cmeq	v19.4s, v19.4s, v1.4s
	cmeq	v20.4s, v20.4s, v1.4s
	orr	v4.16b, v4.16b, v5.16b
	bic	v16.16b, v23.16b, v16.16b
	bic	v17.16b, v7.16b, v17.16b
	ushll2	v27.2d, v21.4s, #0
	ushll2	v5.2d, v22.4s, #0
	ldr	q1, [sp, #1344]                 // 16-byte Folded Reload
	orr	v0.16b, v2.16b, v0.16b
	ushll2	v25.2d, v19.4s, #0
	ushll2	v26.2d, v20.4s, #0
	orr	v3.16b, v17.16b, v3.16b
	bic	v17.16b, v1.16b, v24.16b
	ushll	v2.2d, v19.2s, #0
	bic	v27.16b, v31.16b, v27.16b
	bic	v5.16b, v8.16b, v5.16b
	ldr	q8, [sp, #1056]                 // 16-byte Folded Reload
	str	q0, [sp, #816]                  // 16-byte Folded Spill
	orr	v0.16b, v16.16b, v4.16b
	bic	v24.16b, v29.16b, v25.16b
	ldp	q1, q6, [x11, #64]
	bic	v26.16b, v30.16b, v26.16b
	orr	v30.16b, v17.16b, v3.16b
	orr	v19.16b, v5.16b, v27.16b
	ushll	v5.2d, v20.2s, #0
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	mvni	v0.4s, #128, lsl #24
	bic	v2.16b, v11.16b, v2.16b
	stp	q6, q1, [sp, #272]              // 32-byte Folded Spill
	orr	v17.16b, v26.16b, v24.16b
	ushll	v20.2d, v21.2s, #0
	ushll	v21.2d, v22.2s, #0
	bic	v26.16b, v8.16b, v5.16b
	mvni	v5.4s, #128, lsl #24
	cmeq	v3.4s, v1.4s, v0.4s
	cmeq	v16.4s, v6.4s, v0.4s
	mov	v25.16b, v15.16b
	ldp	q4, q1, [x11, #96]
	bic	v20.16b, v12.16b, v20.16b
	bic	v21.16b, v15.16b, v21.16b
	orr	v6.16b, v19.16b, v17.16b
	ldr	q31, [x11, #208]
	ushll2	v22.2d, v3.4s, #0
	ushll	v3.2d, v3.2s, #0
	ushll2	v24.2d, v16.4s, #0
	stp	q4, q1, [sp, #208]              // 32-byte Folded Spill
	ushll	v27.2d, v16.2s, #0
	cmeq	v28.4s, v4.4s, v0.4s
	orr	v16.16b, v26.16b, v2.16b
	ldr	q2, [sp, #1296]                 // 16-byte Folded Reload
	orr	v19.16b, v21.16b, v20.16b
	bic	v26.16b, v14.16b, v3.16b
	cmeq	v14.4s, v1.4s, v0.4s
	bic	v22.16b, v9.16b, v22.16b
	ldp	q1, q0, [x11, #128]
	bic	v24.16b, v10.16b, v24.16b
	bic	v27.16b, v2.16b, v27.16b
	ushll2	v29.2d, v28.4s, #0
	orr	v16.16b, v19.16b, v16.16b
	ldp	q11, q12, [sp, #960]            // 32-byte Folded Reload
	str	q31, [sp, #128]                 // 16-byte Folded Spill
	stp	q1, q0, [sp, #176]              // 32-byte Folded Spill
	cmeq	v21.4s, v1.4s, v5.4s
	orr	v17.16b, v24.16b, v22.16b
	ldp	q1, q2, [x11, #176]
	ushll	v22.2d, v28.2s, #0
	orr	v20.16b, v27.16b, v26.16b
	bic	v24.16b, v13.16b, v29.16b
	ushll	v27.2d, v14.2s, #0
	cmeq	v13.4s, v0.4s, v5.4s
	ushll2	v26.2d, v14.4s, #0
	sshll	v15.2d, v21.2s, #0
	stp	q2, q1, [sp, #144]              // 32-byte Folded Spill
	cmeq	v4.4s, v1.4s, v5.4s
	ldr	q1, [sp, #1312]                 // 16-byte Folded Reload
	cmeq	v0.4s, v2.4s, v5.4s
	sshll2	v21.2d, v21.4s, #0
	ldr	q29, [sp, #1152]                // 16-byte Folded Reload
	bic	v22.16b, v1.16b, v22.16b
	ldr	q1, [sp, #1328]                 // 16-byte Folded Reload
	ldr	q14, [sp, #1136]                // 16-byte Folded Reload
	sshll	v2.2d, v4.2s, #0
	bic	v26.16b, v18.16b, v26.16b
	orr	v17.16b, v24.16b, v17.16b
	bic	v27.16b, v1.16b, v27.16b
	sshll	v1.2d, v13.2s, #0
	sshll	v3.2d, v0.2s, #0
	orr	v19.16b, v22.16b, v20.16b
	bic	v21.16b, v29.16b, v21.16b
	bic	v15.16b, v14.16b, v15.16b
	sshll2	v13.2d, v13.4s, #0
	sshll2	v4.2d, v4.4s, #0
	sshll2	v0.2d, v0.4s, #0
	bic	v22.16b, v7.16b, v1.16b
	ldr	q1, [sp, #1216]                 // 16-byte Folded Reload
	ldr	q7, [sp, #1200]                 // 16-byte Folded Reload
	orr	v20.16b, v15.16b, v27.16b
	orr	v21.16b, v21.16b, v26.16b
	cmeq	v5.4s, v31.4s, v5.4s
	bic	v3.16b, v1.16b, v3.16b
	mov	v28.16b, v1.16b
	ldr	q1, [sp, #720]                  // 16-byte Folded Reload
	bic	v2.16b, v7.16b, v2.16b
	bic	v24.16b, v23.16b, v13.16b
	orr	v23.16b, v19.16b, v16.16b
	orr	v1.16b, v30.16b, v1.16b
	ldp	q18, q30, [x11, #224]
	ldp	q16, q9, [x10, #192]
	orr	v19.16b, v22.16b, v20.16b
	orr	v3.16b, v3.16b, v2.16b
	mvni	v2.4s, #128, lsl #24
	bic	v4.16b, v11.16b, v4.16b
	str	q1, [sp, #720]                  // 16-byte Folded Spill
	orr	v1.16b, v17.16b, v6.16b
	ldr	q17, [x11, #160]
	orr	v6.16b, v24.16b, v21.16b
	str	q18, [sp, #80]                  // 16-byte Folded Spill
	bic	v0.16b, v12.16b, v0.16b
	sshll2	v20.2d, v5.4s, #0
	cmeq	v21.4s, v17.4s, v2.4s
	cmeq	v22.4s, v18.4s, v2.4s
	ldp	q10, q18, [sp, #992]            // 32-byte Folded Reload
	str	q16, [sp, #400]                 // 16-byte Folded Spill
	cmeq	v24.4s, v16.4s, v2.4s
	ldr	q16, [sp, #1024]                // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v4.16b
	cmeq	v15.4s, v30.4s, v2.4s
	stp	q30, q17, [sp, #96]             // 32-byte Folded Spill
	sshll2	v26.2d, v22.4s, #0
	bic	v4.16b, v10.16b, v20.16b
	sshll	v20.2d, v21.2s, #0
	sshll2	v21.2d, v21.4s, #0
	cmeq	v27.4s, v16.4s, v2.4s
	ldr	q2, [sp, #944]                  // 16-byte Folded Reload
	sshll	v5.2d, v5.2s, #0
	sshll	v13.2d, v24.2s, #0
	mvni	v30.4s, #128, lsl #24
	str	q9, [sp, #464]                  // 16-byte Folded Spill
	bic	v21.16b, v2.16b, v21.16b
	mov	v17.16b, v2.16b
	ldr	q2, [sp, #1344]                 // 16-byte Folded Reload
	orr	v0.16b, v4.16b, v0.16b
	sshll	v4.2d, v22.2s, #0
	sshll	v22.2d, v27.2s, #0
	bic	v20.16b, v2.16b, v20.16b
	ldr	q2, [sp, #1248]                 // 16-byte Folded Reload
	bic	v5.16b, v18.16b, v5.16b
	orr	v6.16b, v21.16b, v6.16b
	sshll2	v27.2d, v27.4s, #0
	and	x11, x30, x25
	bic	v26.16b, v2.16b, v26.16b
	ldr	q2, [sp, #1232]                 // 16-byte Folded Reload
	bic	v22.16b, v7.16b, v22.16b
	ldr	q7, [sp, #48]                   // 16-byte Folded Reload
	orr	v3.16b, v5.16b, v3.16b
	bic	v5.16b, v28.16b, v13.16b
	bic	v4.16b, v2.16b, v4.16b
	movi	v2.4s, #10
	sshll2	v13.2d, v15.4s, #0
	orr	v0.16b, v26.16b, v0.16b
	sshll	v15.2d, v15.2s, #0
	orr	v20.16b, v20.16b, v19.16b
	orr	v19.16b, v5.16b, v22.16b
	orr	v21.16b, v6.16b, v1.16b
	sshll2	v26.2d, v24.4s, #0
	orr	v3.16b, v4.16b, v3.16b
	ldr	q4, [sp, #1280]                 // 16-byte Folded Reload
	ldr	q28, [sp, #832]                 // 16-byte Folded Reload
	smin	v16.4s, v7.4s, v2.4s
	ldr	q7, [sp, #64]                   // 16-byte Folded Reload
	orr	v20.16b, v20.16b, v23.16b
	bic	v4.16b, v4.16b, v15.16b
	cmeq	v15.4s, v9.4s, v30.4s
	smin	v31.4s, v7.4s, v2.4s
	ldr	q7, [sp, #1264]                 // 16-byte Folded Reload
	bic	v13.16b, v7.16b, v13.16b
	orr	v24.16b, v4.16b, v3.16b
	bic	v4.16b, v11.16b, v27.16b
	sshll2	v5.2d, v15.4s, #0
	sshll	v6.2d, v15.2s, #0
	orr	v22.16b, v13.16b, v0.16b
	ldr	q0, [sp, #256]                  // 16-byte Folded Reload
	bic	v5.16b, v10.16b, v5.16b
	bic	v6.16b, v18.16b, v6.16b
	cmgt	v1.4s, v31.4s, v0.4s
	ldp	q7, q0, [sp, #304]              // 32-byte Folded Reload
	cmgt	v3.4s, v16.4s, v0.4s
	ldp	q0, q23, [sp, #368]             // 32-byte Folded Reload
	sshll2	v7.2d, v7.4s, #0
	smin	v30.4s, v0.4s, v2.4s
	bic	v0.16b, v12.16b, v26.16b
	ushll	v26.2d, v1.2s, #0
	bic	v7.16b, v17.16b, v7.16b
	smin	v23.4s, v23.4s, v2.4s
	ushll	v27.2d, v3.2s, #0
	ushll2	v3.2d, v3.4s, #0
	ushll2	v1.2d, v1.4s, #0
	orr	v0.16b, v0.16b, v4.16b
	orr	v4.16b, v22.16b, v21.16b
	orr	v21.16b, v24.16b, v20.16b
	mov	v20.16b, v17.16b
	ldp	q24, q17, [sp, #416]            // 32-byte Folded Reload
	and	v22.16b, v26.16b, v8.16b
	and	v26.16b, v27.16b, v28.16b
	str	q30, [sp, #256]                 // 16-byte Folded Spill
	orr	v0.16b, v5.16b, v0.16b
	orr	v27.16b, v21.16b, v4.16b
	smin	v9.4s, v24.4s, v2.4s
	smin	v8.4s, v17.4s, v2.4s
	ldp	q24, q17, [sp, #336]            // 32-byte Folded Reload
	orr	v5.16b, v22.16b, v26.16b
	cmgt	v13.4s, v23.4s, v24.4s
	cmgt	v24.4s, v30.4s, v17.4s
	ldr	q17, [sp, #240]                 // 16-byte Folded Reload
	str	q9, [sp, #64]                   // 16-byte Folded Spill
	orr	v7.16b, v7.16b, v17.16b
	stp	q8, q23, [sp, #304]             // 32-byte Folded Spill
	ushll	v4.2d, v13.2s, #0
	ushll2	v21.2d, v13.4s, #0
	stp	q0, q7, [sp, #416]              // 32-byte Folded Spill
	ldr	q0, [sp, #448]                  // 16-byte Folded Reload
	orr	v7.16b, v6.16b, v19.16b
	and	v4.16b, v4.16b, v25.16b
	cmgt	v0.4s, v16.4s, v0.4s
	str	q0, [sp, #336]                  // 16-byte Folded Spill
	ldp	q6, q0, [sp, #496]              // 32-byte Folded Reload
	smin	v16.4s, v6.4s, v2.4s
	smin	v6.4s, v0.4s, v2.4s
	ldr	q0, [sp, #272]                  // 16-byte Folded Reload
	cmgt	v19.4s, v8.4s, v0.4s
	ldr	q0, [sp, #288]                  // 16-byte Folded Reload
	ldr	q8, [sp, #880]                  // 16-byte Folded Reload
	cmgt	v22.4s, v9.4s, v0.4s
	ldr	q0, [sp, #208]                  // 16-byte Folded Reload
	stp	q16, q7, [sp, #368]             // 32-byte Folded Spill
	ushll	v7.2d, v24.2s, #0
	ldp	q15, q9, [sp, #848]             // 32-byte Folded Reload
	cmgt	v13.4s, v16.4s, v0.4s
	ldr	q0, [sp, #528]                  // 16-byte Folded Reload
	ushll	v25.2d, v19.2s, #0
	ushll2	v24.2d, v24.4s, #0
	ushll	v26.2d, v22.2s, #0
	ushll2	v22.2d, v22.4s, #0
	and	v7.16b, v7.16b, v9.16b
	smin	v17.4s, v0.4s, v2.4s
	ldr	q0, [sp, #1040]                 // 16-byte Folded Reload
	and	v1.16b, v1.16b, v15.16b
	str	q6, [sp, #448]                  // 16-byte Folded Spill
	and	v3.16b, v3.16b, v0.16b
	ldr	q0, [sp, #1072]                 // 16-byte Folded Reload
	and	v24.16b, v24.16b, v8.16b
	orr	v7.16b, v4.16b, v7.16b
	ldr	q4, [sp, #480]                  // 16-byte Folded Reload
	and	v21.16b, v21.16b, v0.16b
	ldr	q0, [sp, #1296]                 // 16-byte Folded Reload
	str	q17, [sp, #352]                 // 16-byte Folded Spill
	cmgt	v16.4s, v31.4s, v4.4s
	ldr	q4, [sp, #224]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v3.16b
	and	v25.16b, v25.16b, v0.16b
	ldr	q0, [sp, #1088]                 // 16-byte Folded Reload
	orr	v5.16b, v7.16b, v5.16b
	cmgt	v7.4s, v17.4s, v4.4s
	ldr	q4, [sp, #688]                  // 16-byte Folded Reload
	orr	v23.16b, v21.16b, v24.16b
	and	v26.16b, v26.16b, v0.16b
	ushll	v0.2d, v13.2s, #0
	ldr	q3, [sp, #176]                  // 16-byte Folded Reload
	smin	v17.4s, v4.4s, v2.4s
	ldr	q4, [sp, #1312]                 // 16-byte Folded Reload
	cmgt	v3.4s, v6.4s, v3.4s
	orr	v6.16b, v23.16b, v1.16b
	orr	v24.16b, v25.16b, v26.16b
	and	v0.16b, v0.16b, v4.16b
	ushll2	v25.2d, v19.4s, #0
	ushll2	v19.2d, v7.4s, #0
	ushll	v7.2d, v7.2s, #0
	ldr	q26, [sp, #912]                 // 16-byte Folded Reload
	sshll2	v31.2d, v3.4s, #0
	sshll	v3.2d, v3.2s, #0
	orr	v24.16b, v0.16b, v24.16b
	ldr	q0, [sp, #544]                  // 16-byte Folded Reload
	and	v25.16b, v25.16b, v26.16b
	smin	v21.4s, v0.4s, v2.4s
	ldr	q0, [sp, #704]                  // 16-byte Folded Reload
	and	v3.16b, v3.16b, v14.16b
	and	v31.16b, v31.16b, v29.16b
	smin	v4.4s, v0.4s, v2.4s
	ldr	q0, [sp, #1104]                 // 16-byte Folded Reload
	and	v22.16b, v22.16b, v0.16b
	ldr	q0, [sp, #1328]                 // 16-byte Folded Reload
	str	q21, [sp, #480]                 // 16-byte Folded Spill
	and	v7.16b, v7.16b, v0.16b
	ldr	q0, [sp, #1120]                 // 16-byte Folded Reload
	stp	q4, q17, [sp, #496]             // 32-byte Folded Spill
	orr	v22.16b, v25.16b, v22.16b
	ldr	q25, [sp, #1232]                // 16-byte Folded Reload
	and	v19.16b, v19.16b, v0.16b
	ldr	q0, [sp, #736]                  // 16-byte Folded Reload
	orr	v30.16b, v3.16b, v7.16b
	smin	v1.4s, v0.4s, v2.4s
	ldp	q3, q0, [sp, #144]              // 32-byte Folded Reload
	orr	v19.16b, v31.16b, v19.16b
	cmgt	v29.4s, v17.4s, v3.4s
	orr	v17.16b, v24.16b, v5.16b
	cmgt	v24.4s, v4.4s, v0.4s
	ldp	q3, q0, [sp, #768]              // 32-byte Folded Reload
	sshll	v7.2d, v29.2s, #0
	sshll2	v29.2d, v29.4s, #0
	smin	v5.4s, v0.4s, v2.4s
	ldr	q0, [sp, #192]                  // 16-byte Folded Reload
	smin	v23.4s, v3.4s, v2.4s
	ldr	q3, [sp, #800]                  // 16-byte Folded Reload
	and	v29.16b, v29.16b, v12.16b
	ldr	q12, [sp, #1104]                // 16-byte Folded Reload
	cmgt	v31.4s, v21.4s, v0.4s
	ldr	q0, [sp, #128]                  // 16-byte Folded Reload
	smin	v21.4s, v3.4s, v2.4s
	ldr	q3, [sp, #1200]                 // 16-byte Folded Reload
	ldr	q2, [sp, #1216]                 // 16-byte Folded Reload
	cmgt	v14.4s, v1.4s, v0.4s
	sshll	v0.2d, v24.2s, #0
	stp	q23, q1, [sp, #528]             // 32-byte Folded Spill
	ushll2	v1.2d, v13.4s, #0
	and	v7.16b, v7.16b, v2.16b
	sshll2	v2.2d, v31.4s, #0
	sshll	v31.2d, v31.2s, #0
	ldr	q13, [sp, #928]                 // 16-byte Folded Reload
	sshll2	v24.2d, v24.4s, #0
	and	v3.16b, v0.16b, v3.16b
	ldr	q0, [sp, #80]                   // 16-byte Folded Reload
	stp	q5, q21, [sp, #784]             // 32-byte Folded Spill
	and	v1.16b, v1.16b, v13.16b
	sshll2	v4.2d, v14.4s, #0
	sshll	v14.2d, v14.2s, #0
	cmgt	v0.4s, v5.4s, v0.4s
	ldr	q5, [sp, #1184]                 // 16-byte Folded Reload
	and	v24.16b, v24.16b, v11.16b
	orr	v3.16b, v7.16b, v3.16b
	ldr	q11, [sp, #1072]                // 16-byte Folded Reload
	and	v31.16b, v31.16b, v5.16b
	ldr	q5, [sp, #1168]                 // 16-byte Folded Reload
	and	v4.16b, v4.16b, v10.16b
	and	v2.16b, v2.16b, v5.16b
	orr	v5.16b, v1.16b, v22.16b
	ldr	q1, [sp, #112]                  // 16-byte Folded Reload
	orr	v22.16b, v29.16b, v24.16b
	and	v24.16b, v14.16b, v18.16b
	sshll	v29.2d, v0.2s, #0
	cmgt	v7.4s, v23.4s, v1.4s
	ldr	q1, [sp, #96]                   // 16-byte Folded Reload
	sshll2	v0.2d, v0.4s, #0
	orr	v2.16b, v2.16b, v19.16b
	orr	v19.16b, v31.16b, v30.16b
	orr	v6.16b, v5.16b, v6.16b
	cmgt	v30.4s, v21.4s, v1.4s
	ldr	q21, [sp, #336]                 // 16-byte Folded Reload
	orr	v3.16b, v24.16b, v3.16b
	sshll	v31.2d, v7.2s, #0
	sshll2	v7.2d, v7.4s, #0
	ldr	q1, [sp, #1344]                 // 16-byte Folded Reload
	ushll	v24.2d, v21.2s, #0
	orr	v4.16b, v4.16b, v22.16b
	and	v22.16b, v29.16b, v25.16b
	ushll	v29.2d, v16.2s, #0
	mov	v23.16b, v28.16b
	sshll2	v14.2d, v30.4s, #0
	and	v7.16b, v7.16b, v20.16b
	and	v31.16b, v31.16b, v1.16b
	ldr	q20, [sp, #1248]                // 16-byte Folded Reload
	ext	v1.16b, v27.16b, v27.16b, #8
	and	v5.16b, v24.16b, v28.16b
	ldr	q28, [sp, #1056]                // 16-byte Folded Reload
	and	v0.16b, v0.16b, v20.16b
	sshll	v30.2d, v30.2s, #0
	orr	v3.16b, v22.16b, v3.16b
	and	v24.16b, v29.16b, v28.16b
	ldr	q22, [sp, #256]                 // 16-byte Folded Reload
	orr	v2.16b, v7.16b, v2.16b
	ldr	q7, [sp, #1264]                 // 16-byte Folded Reload
	orr	v19.16b, v31.16b, v19.16b
	ushll2	v16.2d, v16.4s, #0
	orr	v18.8b, v27.8b, v1.8b
	ldr	q1, [sp, #576]                  // 16-byte Folded Reload
	orr	v0.16b, v0.16b, v4.16b
	ldr	q4, [sp, #1280]                 // 16-byte Folded Reload
	orr	v5.16b, v24.16b, v5.16b
	ldr	q24, [sp, #320]                 // 16-byte Folded Reload
	cmgt	v22.4s, v22.4s, v1.4s
	ldr	q1, [sp, #592]                  // 16-byte Folded Reload
	orr	v6.16b, v2.16b, v6.16b
	and	v4.16b, v30.16b, v4.16b
	ldr	q2, [sp, #64]                   // 16-byte Folded Reload
	and	v7.16b, v14.16b, v7.16b
	cmgt	v24.4s, v24.4s, v1.4s
	ldr	q1, [sp, #640]                  // 16-byte Folded Reload
	orr	v17.16b, v19.16b, v17.16b
	ushll	v29.2d, v22.2s, #0
	and	v16.16b, v16.16b, v15.16b
	orr	v3.16b, v4.16b, v3.16b
	cmgt	v4.4s, v2.4s, v1.4s
	ldp	q19, q1, [x10, #224]
	orr	v0.16b, v7.16b, v0.16b
	ushll	v30.2d, v24.2s, #0
	ldr	q2, [sp, #672]                  // 16-byte Folded Reload
	str	q1, [sp, #736]                  // 16-byte Folded Spill
	mvni	v1.4s, #128, lsl #24
	and	v29.16b, v29.16b, v9.16b
	orr	v3.16b, v3.16b, v17.16b
	ushll2	v17.2d, v22.4s, #0
	ushll2	v24.2d, v24.4s, #0
	orr	v0.16b, v0.16b, v6.16b
	ushll2	v6.2d, v21.4s, #0
	mov	v21.16b, v9.16b
	cmeq	v7.4s, v19.4s, v1.4s
	ldr	q1, [sp, #304]                  // 16-byte Folded Reload
	ldr	q9, [sp, #896]                  // 16-byte Folded Reload
	str	q19, [sp, #704]                 // 16-byte Folded Spill
	and	v17.16b, v17.16b, v8.16b
	and	v24.16b, v24.16b, v11.16b
	cmgt	v19.4s, v1.4s, v2.4s
	and	v30.16b, v30.16b, v9.16b
	ldr	q1, [sp, #1040]                 // 16-byte Folded Reload
	sshll	v22.2d, v7.2s, #0
	ldr	q27, [sp, #384]                 // 16-byte Folded Reload
	orr	v0.16b, v3.16b, v0.16b
	and	v6.16b, v6.16b, v1.16b
	mov	v2.16b, v15.16b
	ldr	q15, [sp, #1296]                // 16-byte Folded Reload
	orr	v29.16b, v30.16b, v29.16b
	ushll	v31.2d, v19.2s, #0
	ushll	v3.2d, v4.2s, #0
	bic	v22.16b, v25.16b, v22.16b
	ldr	q25, [sp, #1088]                // 16-byte Folded Reload
	fmov	x8, d18
	orr	v10.16b, v16.16b, v6.16b
	orr	v6.16b, v24.16b, v17.16b
	ushll2	v4.2d, v4.4s, #0
	ldp	q24, q17, [sp, #352]            // 32-byte Folded Reload
	orr	v16.16b, v29.16b, v5.16b
	ldr	q5, [sp, #608]                  // 16-byte Folded Reload
	orr	v22.16b, v22.16b, v27.16b
	and	v30.16b, v31.16b, v15.16b
	ext	v31.16b, v0.16b, v0.16b, #8
	ushll2	v18.2d, v19.4s, #0
	and	v3.16b, v3.16b, v25.16b
	cmgt	v17.4s, v17.4s, v5.4s
	and	v4.16b, v4.16b, v12.16b
	sshll2	v7.2d, v7.4s, #0
	str	q22, [sp, #768]                 // 16-byte Folded Spill
	ldr	q22, [sp, #560]                 // 16-byte Folded Reload
	and	x10, x28, x29
	and	v18.16b, v18.16b, v26.16b
	orr	v3.16b, v30.16b, v3.16b
	and	x10, x10, x11
	ushll	v19.2d, v17.2s, #0
	cmgt	v24.4s, v24.4s, v22.4s
	ldr	q22, [sp, #1312]                // 16-byte Folded Reload
	orr	v0.8b, v0.8b, v31.8b
	ushll2	v17.2d, v17.4s, #0
	ldr	x11, [sp, #16]                  // 8-byte Folded Reload
	orr	v18.16b, v18.16b, v4.16b
	ldr	q4, [sp, #448]                  // 16-byte Folded Reload
	bic	v7.16b, v20.16b, v7.16b
	and	v19.16b, v19.16b, v22.16b
	and	x10, x10, x27
	ldr	x11, [x11, x24]
	fmov	x12, d0
	ldr	q0, [sp, #656]                  // 16-byte Folded Reload
	and	x10, x10, x14
	and	v17.16b, v17.16b, v13.16b
	and	x11, x11, x8
	ldr	q20, [sp, #1152]                // 16-byte Folded Reload
	orr	v3.16b, v19.16b, v3.16b
	cmgt	v0.4s, v4.4s, v0.4s
	ldr	q4, [sp, #416]                  // 16-byte Folded Reload
	and	x8, x10, x12
	ushll	v19.2d, v24.2s, #0
	ushll2	v24.2d, v24.4s, #0
	orr	v5.16b, v7.16b, v4.16b
	and	x8, x8, x11
	orr	v4.16b, v6.16b, v10.16b
	orr	v3.16b, v3.16b, v16.16b
	dup	v27.2d, x8
	sshll	v6.2d, v0.2s, #0
	sshll2	v0.2d, v0.4s, #0
	ldr	q7, [sp, #1328]                 // 16-byte Folded Reload
	ldr	x8, [sp, #40]                   // 8-byte Folded Reload
	stp	q3, q5, [sp, #672]              // 32-byte Folded Spill
	orr	v3.16b, v17.16b, v18.16b
	and	v18.16b, v27.16b, v1.16b
	ldr	q1, [sp, #1136]                 // 16-byte Folded Reload
	and	v17.16b, v27.16b, v23.16b
	and	v29.16b, v27.16b, v8.16b
	movi	v5.4s, #2
	and	v8.16b, v27.16b, v12.16b
	and	v30.16b, v27.16b, v25.16b
	stp	q3, q4, [sp, #640]              // 32-byte Folded Spill
	ldr	q4, [sp, #1120]                 // 16-byte Folded Reload
	and	v3.16b, v19.16b, v7.16b
	and	v19.16b, v0.16b, v20.16b
	and	v0.16b, v6.16b, v1.16b
	and	v6.16b, v27.16b, v2.16b
	and	v16.16b, v24.16b, v4.16b
	and	v24.16b, v27.16b, v28.16b
	and	v28.16b, v27.16b, v21.16b
	ldr	q2, [sp, #624]                  // 16-byte Folded Reload
	ldr	q21, [sp, #480]                 // 16-byte Folded Reload
	cmeq	v18.2d, v18.2d, #0
	cmeq	v17.2d, v17.2d, #0
	cmeq	v6.2d, v6.2d, #0
	cmeq	v8.2d, v8.2d, #0
	cmgt	v31.4s, v21.4s, v2.4s
	orr	v21.16b, v0.16b, v3.16b
	orr	v3.16b, v19.16b, v16.16b
	cmeq	v16.2d, v24.2d, #0
	cmeq	v24.2d, v28.2d, #0
	ldr	q2, [sp, #1168]                 // 16-byte Folded Reload
	cmeq	v19.2d, v29.2d, #0
	uzp1	v0.4s, v17.4s, v18.4s
	and	v17.16b, v27.16b, v11.16b
	sshll2	v28.2d, v31.4s, #0
	and	v29.16b, v27.16b, v9.16b
	cmeq	v30.2d, v30.2d, #0
	uzp1	v23.4s, v16.4s, v6.4s
	and	v6.16b, v27.16b, v26.16b
	ldr	x8, [x8, x24]
	cmeq	v17.2d, v17.2d, #0
	uzp1	v18.4s, v24.4s, v19.4s
	and	v24.16b, v27.16b, v15.16b
	and	v16.16b, v28.16b, v2.16b
	cmeq	v28.2d, v29.2d, #0
	and	v11.16b, v0.16b, v5.16b
	mvn	v12.16b, v0.16b
	cmeq	v6.2d, v6.2d, #0
	stp	q0, q23, [sp, #608]             // 32-byte Folded Spill
	and	v15.16b, v23.16b, v5.16b
	mvn	v29.16b, v23.16b
	orr	v0.16b, v16.16b, v3.16b
	uzp1	v19.4s, v28.4s, v17.4s
	uzp1	v3.4s, v30.4s, v8.4s
	ldp	q17, q16, [sp, #496]            // 32-byte Folded Reload
	and	v30.16b, v27.16b, v13.16b
	cmeq	v14.2d, v24.2d, #0
	and	v26.16b, v18.16b, v5.16b
	ldr	q28, [sp, #944]                 // 16-byte Folded Reload
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [sp, #1024]                 // 16-byte Folded Reload
	stp	q3, q18, [sp, #576]             // 32-byte Folded Spill
	and	v8.16b, v19.16b, v5.16b
	cmgt	v10.4s, v17.4s, v0.4s
	ldr	q0, [sp, #400]                  // 16-byte Folded Reload
	sub	v17.4s, v15.4s, v29.4s
	and	v29.16b, v27.16b, v22.16b
	and	v15.16b, v27.16b, v7.16b
	str	q19, [sp, #560]                 // 16-byte Folded Spill
	cmgt	v9.4s, v16.4s, v0.4s
	sub	v16.4s, v11.4s, v12.4s
	mov	v0.16b, v18.16b
	uzp1	v18.4s, v14.4s, v6.4s
	mvn	v11.16b, v19.16b
	and	v12.16b, v3.16b, v5.16b
	cmeq	v29.2d, v29.2d, #0
	mvn	v14.16b, v3.16b
	str	q17, [sp, #1888]
	mvn	v6.16b, v0.16b
	and	v0.16b, v27.16b, v4.16b
	ldr	q3, [sp, #1184]                 // 16-byte Folded Reload
	str	q16, [sp, #1872]
	cmeq	v16.2d, v30.2d, #0
	cmeq	v30.2d, v15.2d, #0
	sub	v17.4s, v8.4s, v11.4s
	str	q18, [sp, #1024]                // 16-byte Folded Spill
	and	v8.16b, v18.16b, v5.16b
	cmeq	v0.2d, v0.2d, #0
	mvn	v11.16b, v18.16b
	sub	v12.4s, v12.4s, v14.4s
	uzp1	v4.4s, v29.4s, v16.4s
	and	v16.16b, v27.16b, v1.16b
	and	v29.16b, v27.16b, v20.16b
	and	v14.16b, v27.16b, v2.16b
	sshll	v2.2d, v31.2s, #0
	sshll2	v15.2d, v10.4s, #0
	uzp1	v18.4s, v30.4s, v0.4s
	and	v31.16b, v27.16b, v3.16b
	sub	v6.4s, v26.4s, v6.4s
	cmeq	v29.2d, v29.2d, #0
	cmeq	v16.2d, v16.2d, #0
	sub	v11.4s, v8.4s, v11.4s
	and	v1.16b, v4.16b, v5.16b
	mvn	v0.16b, v4.16b
	and	v2.16b, v2.16b, v3.16b
	cmeq	v8.2d, v14.2d, #0
	cmeq	v31.2d, v31.2d, #0
	sshll2	v14.2d, v9.4s, #0
	uzp1	v19.4s, v16.4s, v29.4s
	ldp	q16, q7, [sp, #960]             // 32-byte Folded Reload
	mvn	v3.16b, v18.16b
	sub	v1.4s, v1.4s, v0.4s
	orr	v0.16b, v2.16b, v21.16b
	stp	q18, q4, [sp, #496]             // 32-byte Folded Spill
	uzp1	v13.4s, v31.4s, v8.4s
	ldr	q30, [sp, #1344]                // 16-byte Folded Reload
	and	v29.16b, v15.16b, v16.16b
	and	v15.16b, v18.16b, v5.16b
	str	q17, [sp, #1920]
	and	v4.16b, v19.16b, v5.16b
	mvn	v17.16b, v19.16b
	str	q6, [sp, #1904]
	ldp	q6, q2, [sp, #528]              // 32-byte Folded Reload
	and	v14.16b, v14.16b, v7.16b
	sub	v3.4s, v15.4s, v3.4s
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	ldr	q0, [sp, #752]                  // 16-byte Folded Reload
	ldr	q18, [sp, #1200]                // 16-byte Folded Reload
	str	q1, [sp, #1968]
	and	v1.16b, v13.16b, v5.16b
	cmgt	v8.4s, v6.4s, v0.4s
	ldr	q0, [sp, #464]                  // 16-byte Folded Reload
	ldr	q6, [sp, #1216]                 // 16-byte Folded Reload
	orr	v14.16b, v14.16b, v29.16b
	mvn	v23.16b, v13.16b
	and	v25.16b, v27.16b, v30.16b
	str	q3, [sp, #1984]
	sub	v3.4s, v4.4s, v17.4s
	and	v4.16b, v27.16b, v16.16b
	and	v29.16b, v27.16b, v28.16b
	and	v17.16b, v27.16b, v18.16b
	str	q11, [sp, #1952]
	cmgt	v22.4s, v2.4s, v0.4s
	and	v31.16b, v27.16b, v6.16b
	and	v11.16b, v27.16b, v7.16b
	cmeq	v2.2d, v4.2d, #0
	ldp	q4, q7, [sp, #992]              // 32-byte Folded Reload
	str	q19, [sp, #448]                 // 16-byte Folded Spill
	ldr	q21, [sp, #1232]                // 16-byte Folded Reload
	ldr	q19, [sp, #1248]                // 16-byte Folded Reload
	sub	v1.4s, v1.4s, v23.4s
	cmeq	v23.2d, v29.2d, #0
	cmeq	v25.2d, v25.2d, #0
	cmeq	v17.2d, v17.2d, #0
	str	q12, [sp, #1936]
	and	v29.16b, v27.16b, v7.16b
	and	v12.16b, v27.16b, v4.16b
	cmeq	v11.2d, v11.2d, #0
	cmeq	v31.2d, v31.2d, #0
	and	v15.16b, v27.16b, v21.16b
	and	v0.16b, v27.16b, v19.16b
	ldr	q20, [sp, #1280]                // 16-byte Folded Reload
	uzp1	v26.4s, v25.4s, v23.4s
	ldr	q16, [sp, #1264]                // 16-byte Folded Reload
	uzp1	v17.4s, v17.4s, v2.4s
	cmeq	v25.2d, v12.2d, #0
	cmeq	v29.2d, v29.2d, #0
	uzp1	v24.4s, v31.4s, v11.4s
	and	v31.16b, v27.16b, v20.16b
	str	q3, [sp, #2000]
	cmeq	v0.2d, v0.2d, #0
	cmeq	v3.2d, v15.2d, #0
	and	v12.16b, v27.16b, v16.16b
	str	q1, [sp, #2016]
	uzp1	v27.4s, v29.4s, v25.4s
	and	v29.16b, v26.16b, v5.16b
	sshll	v11.2d, v10.2s, #0
	cmeq	v25.2d, v31.2d, #0
	mvn	v31.16b, v26.16b
	mvn	v10.16b, v24.16b
	uzp1	v15.4s, v3.4s, v0.4s
	and	v0.16b, v17.16b, v5.16b
	mvn	v3.16b, v17.16b
	cmeq	v1.2d, v12.2d, #0
	and	v12.16b, v24.16b, v5.16b
	sub	v29.4s, v29.4s, v31.4s
	mvn	v31.16b, v27.16b
	sub	v2.4s, v0.4s, v3.4s
	and	v3.16b, v27.16b, v5.16b
	uzp1	v23.4s, v25.4s, v1.4s
	sshll	v25.2d, v9.2s, #0
	sub	v9.4s, v12.4s, v10.4s
	and	v10.16b, v11.16b, v18.16b
	sshll2	v11.2d, v22.4s, #0
	ldr	q18, [sp, #736]                 // 16-byte Folded Reload
	sub	v3.4s, v3.4s, v31.4s
	str	q29, [sp, #2032]
	and	v12.16b, v15.16b, v5.16b
	str	q2, [sp, #2048]
	ldr	q2, [sp, #784]                  // 16-byte Folded Reload
	and	v25.16b, v25.16b, v6.16b
	and	v29.16b, v11.16b, v4.16b
	ldr	q4, [sp, #704]                  // 16-byte Folded Reload
	sshll	v6.2d, v22.2s, #0
	and	v31.16b, v23.16b, v5.16b
	mvn	v0.16b, v23.16b
	mvn	v1.16b, v15.16b
	cmgt	v2.4s, v2.4s, v4.4s
	mvni	v4.4s, #128, lsl #24
	orr	v25.16b, v25.16b, v10.16b
	str	q3, [sp, #2080]
	and	v3.16b, v6.16b, v7.16b
	sshll	v6.2d, v8.2s, #0
	sub	v0.4s, v31.4s, v0.4s
	sub	v1.4s, v12.4s, v1.4s
	sshll2	v7.2d, v8.4s, #0
	cmeq	v31.4s, v18.4s, v4.4s
	ldr	q4, [sp, #800]                  // 16-byte Folded Reload
	str	q9, [sp, #2064]
	orr	v3.16b, v3.16b, v25.16b
	and	v6.16b, v6.16b, v30.16b
	orr	v29.16b, v29.16b, v14.16b
	cmgt	v25.4s, v4.4s, v18.4s
	ldp	q18, q4, [sp, #640]             // 32-byte Folded Reload
	str	q0, [sp, #2112]
	and	v0.16b, v7.16b, v28.16b
	sshll2	v7.2d, v31.4s, #0
	str	q1, [sp, #2096]
	sshll	v1.2d, v2.2s, #0
	sshll2	v2.2d, v2.4s, #0
	orr	v9.16b, v18.16b, v4.16b
	ldr	q4, [sp, #416]                  // 16-byte Folded Reload
	sshll2	v10.2d, v25.4s, #0
	sshll	v25.2d, v25.2s, #0
	bic	v7.16b, v16.16b, v7.16b
	sshll	v31.2d, v31.2s, #0
	orr	v6.16b, v6.16b, v4.16b
	ldr	q4, [sp, #480]                  // 16-byte Folded Reload
	and	v2.16b, v2.16b, v19.16b
	and	v1.16b, v1.16b, v21.16b
	orr	v0.16b, v0.16b, v4.16b
	ldr	q4, [sp, #608]                  // 16-byte Folded Reload
	and	v22.16b, v25.16b, v20.16b
	and	v25.16b, v10.16b, v16.16b
	ldr	q16, [sp, #816]                 // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v29.16b
	mov	v18.16b, v4.16b
	ldr	q4, [sp, #432]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v3.16b
	bic	v3.16b, v20.16b, v31.16b
	movi	v31.4s, #3
	orr	v0.16b, v0.16b, v9.16b
	orr	v29.16b, v4.16b, v16.16b
	ldr	q4, [sp, #688]                  // 16-byte Folded Reload
	orr	v2.16b, v25.16b, v2.16b
	orr	v1.16b, v22.16b, v1.16b
	ldr	q16, [sp, #720]                 // 16-byte Folded Reload
	orr	v7.16b, v7.16b, v4.16b
	ldr	q4, [sp, #624]                  // 16-byte Folded Reload
	bsl	v18.16b, v31.16b, v5.16b
	orr	v0.16b, v2.16b, v0.16b
	ldr	q2, [sp, #576]                  // 16-byte Folded Reload
	mov	v20.16b, v4.16b
	ldr	q4, [sp, #768]                  // 16-byte Folded Reload
	bsl	v2.16b, v31.16b, v5.16b
	orr	v7.16b, v7.16b, v29.16b
	orr	v3.16b, v3.16b, v4.16b
	ldr	q4, [sp, #672]                  // 16-byte Folded Reload
	str	q18, [sp, #1616]
	bsl	v20.16b, v31.16b, v5.16b
	orr	v6.16b, v6.16b, v4.16b
	ldr	q4, [sp, #592]                  // 16-byte Folded Reload
	str	q2, [sp, #1680]
	ldr	q2, [sp, #448]                  // 16-byte Folded Reload
	orr	v3.16b, v3.16b, v16.16b
	mov	v19.16b, v4.16b
	ldr	q4, [sp, #560]                  // 16-byte Folded Reload
	orr	v1.16b, v1.16b, v6.16b
	bsl	v2.16b, v31.16b, v5.16b
	str	q20, [sp, #1632]
	mov	v18.16b, v4.16b
	ldr	q4, [sp, #1024]                 // 16-byte Folded Reload
	orr	v3.16b, v3.16b, v7.16b
	bsl	v19.16b, v31.16b, v5.16b
	mov	v6.16b, v4.16b
	orr	v0.16b, v1.16b, v0.16b
	ldp	q1, q4, [sp, #496]              // 32-byte Folded Reload
	str	q2, [sp, #1744]
	mov	v2.16b, v17.16b
	ext	v7.16b, v3.16b, v3.16b, #8
	bsl	v1.16b, v31.16b, v5.16b
	bsl	v18.16b, v31.16b, v5.16b
	bsl	v6.16b, v31.16b, v5.16b
	ext	v16.16b, v0.16b, v0.16b, #8
	mov	v17.16b, v24.16b
	bsl	v2.16b, v31.16b, v5.16b
	str	q19, [sp, #1648]
	orr	v3.8b, v3.8b, v7.8b
	str	q1, [sp, #1728]
	mov	v1.16b, v26.16b
	bsl	v17.16b, v31.16b, v5.16b
	str	q6, [sp, #1696]
	mov	v6.16b, v13.16b
	orr	v0.8b, v0.8b, v16.8b
	str	q18, [sp, #1664]
	mov	v18.16b, v4.16b
	fmov	x12, d3
	bsl	v1.16b, v31.16b, v5.16b
	str	q2, [sp, #1792]
	mov	v2.16b, v23.16b
	bsl	v6.16b, v31.16b, v5.16b
	fmov	x13, d0
	str	q17, [sp, #1808]
	bsl	v18.16b, v31.16b, v5.16b
	and	x12, x8, x12
	bsl	v2.16b, v31.16b, v5.16b
	str	q1, [sp, #1776]
	mov	v1.16b, v15.16b
	and	x8, x13, x25
	str	q6, [sp, #1760]
	mov	v6.16b, v27.16b
	and	x8, x8, x12
	and	x13, x8, x10
	str	q18, [sp, #1712]
	bsl	v1.16b, v31.16b, v5.16b
	str	q2, [sp, #1856]
	bsl	v6.16b, v31.16b, v5.16b
	str	q1, [sp, #1840]
	str	q6, [sp, #1824]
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
	ldr	q0, [sp, #1360]
	ldr	q1, [sp, #1376]
	and	x8, x8, x12
	ldr	q2, [sp, #1392]
	add	x23, x23, #256
	add	x22, x22, #256
	add	x10, x10, x16, lsl #2
	str	x8, [x11, x9, lsl #3]
	add	x9, x9, #1
	lsl	x16, x9, #6
	add	x21, x21, #256
	stp	q0, q1, [x10]
	ldr	q0, [sp, #1408]
	ldr	q1, [sp, #1424]
	cmp	x16, x7
	stp	q2, q0, [x10, #32]
	ldr	q0, [sp, #1440]
	ldr	q2, [sp, #1456]
	stp	q1, q0, [x10, #64]
	ldr	q0, [sp, #1472]
	ldr	q1, [sp, #1488]
	stp	q2, q0, [x10, #96]
	ldr	q0, [sp, #1504]
	ldr	q2, [sp, #1520]
	stp	q1, q0, [x10, #128]
	ldr	q0, [sp, #1536]
	ldr	q1, [sp, #1552]
	stp	q2, q0, [x10, #160]
	ldr	q0, [sp, #1568]
	ldr	q2, [sp, #1584]
	stp	q1, q0, [x10, #192]
	ldr	q0, [sp, #1600]
	stp	q2, q0, [x10, #224]
	b.lt	.LBB0_2
.LBB0_9:
	add	sp, sp, #2384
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
