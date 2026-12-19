	.text
	.attribute	4, 16
	.attribute	5, "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zicsr2p0_zifencei2p0_zve32f1p0_zve32x1p0_zve64d1p0_zve64f1p0_zve64x1p0_zvl128b1p0_zvl32b1p0_zvl64b1p0"
	.file	"k.c"
	.globl	derpish                         # -- Begin function derpish
	.p2align	1
	.type	derpish,@function
derpish:                                # @derpish
# %bb.0:
	addi	sp, sp, -496
	sd	ra, 488(sp)                     # 8-byte Folded Spill
	sd	s0, 480(sp)                     # 8-byte Folded Spill
	sd	s1, 472(sp)                     # 8-byte Folded Spill
	sd	s2, 464(sp)                     # 8-byte Folded Spill
	sd	s3, 456(sp)                     # 8-byte Folded Spill
	sd	s4, 448(sp)                     # 8-byte Folded Spill
	sd	s5, 440(sp)                     # 8-byte Folded Spill
	sd	s6, 432(sp)                     # 8-byte Folded Spill
	sd	s7, 424(sp)                     # 8-byte Folded Spill
	sd	s8, 416(sp)                     # 8-byte Folded Spill
	sd	s9, 408(sp)                     # 8-byte Folded Spill
	sd	s10, 400(sp)                    # 8-byte Folded Spill
	sd	s11, 392(sp)                    # 8-byte Folded Spill
	addi	sp, sp, -1888
	csrr	t0, vlenb
	slli	t0, t0, 1
	sub	sp, sp, t0
	csrr	t0, vlenb
	slli	t0, t0, 1
	add	t0, t0, sp
	lui	t1, 1
	add	t0, t0, t1
	ld	s0, -1696(t0)
	sd	a7, 72(sp)                      # 8-byte Folded Spill
	sd	a5, 64(sp)                      # 8-byte Folded Spill
	sd	a3, 56(sp)                      # 8-byte Folded Spill
	sd	a1, 48(sp)                      # 8-byte Folded Spill
	blez	s0, .LBB0_102
# %bb.1:
	mv	s11, a4
	mv	s5, a2
	mv	s6, a0
	li	a4, 0
	li	a1, 0
	csrr	a0, vlenb
	slli	a0, a0, 1
	add	a0, a0, sp
	lui	a2, 1
	add	a0, a0, a2
	ld	a2, -1672(a0)
	csrr	a0, vlenb
	slli	a0, a0, 1
	add	a0, a0, sp
	lui	a3, 1
	add	a0, a0, a3
	ld	a0, -1680(a0)
	sd	a0, 32(sp)                      # 8-byte Folded Spill
	csrr	a0, vlenb
	slli	a0, a0, 1
	add	a0, a0, sp
	add	a0, a0, a3
	ld	a0, -1704(a0)
	sd	a0, 24(sp)                      # 8-byte Folded Spill
	csrr	a0, vlenb
	slli	a0, a0, 1
	add	a0, a0, sp
	add	a0, a0, a3
	ld	a0, -1712(a0)
	sd	a0, 192(sp)                     # 8-byte Folded Spill
	csrr	t1, vlenb
	srli	s4, t1, 3
	addi	a3, sp, 472
	vsetvli	a0, zero, e64, m4, ta, ma
	vmv.v.x	v8, a3
	addi	a0, sp, 728
	vmv.v.x	v12, a0
	slli	s7, t1, 1
	li	a0, 124
	mul	a0, s4, a0
	sd	a0, 208(sp)                     # 8-byte Folded Spill
	andi	a0, a0, 64
	sd	a0, 200(sp)                     # 8-byte Folded Spill
	srli	s1, t1, 1
	addi	s9, sp, 2008
	addi	s10, sp, 1752
	li	a0, 126
	mul	a0, s4, a0
	sd	a0, 176(sp)                     # 8-byte Folded Spill
	andi	a0, a0, 64
	sd	a0, 168(sp)                     # 8-byte Folded Spill
	srli	s2, t1, 2
	addi	s3, sp, 1496
	addi	t3, sp, 1240
	addi	t4, sp, 472
	li	a7, 64
	li	s8, 16
	lui	a3, 524288
	addiw	t6, a3, -1
	vid.v	v16
	vsetvli	zero, zero, e32, m2, ta, ma
	vmv.v.i	v20, 2
	vmv.v.i	v22, 1
	vsetvli	a0, zero, e64, m2, ta, ma
	vid.v	v24
	addi	a0, sp, 2047
	addi	a0, a0, 225
	vs2r.v	v24, (a0)                       # Unknown-size Folded Spill
	li	ra, 1
	addi	t0, sp, 216
	sd	a2, 16(sp)                      # 8-byte Folded Spill
	mv	a5, a2
	sd	s0, 40(sp)                      # 8-byte Folded Spill
	j	.LBB0_3
.LBB0_2:                                #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 128(sp)                     # 8-byte Folded Reload
	addi	a1, a1, 1
	addi	a4, a4, 64
	addi	s5, s5, 256
	addi	s6, s6, 256
	addi	s11, s11, 256
	addi	a6, a6, 256
	addi	a3, a3, 256
	sd	a3, 192(sp)                     # 8-byte Folded Spill
	addi	a5, a5, 256
	bge	a4, s0, .LBB0_102
.LBB0_3:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_4 Depth 2
                                        #     Child Loop BB0_8 Depth 2
                                        #     Child Loop BB0_11 Depth 2
                                        #     Child Loop BB0_13 Depth 2
                                        #     Child Loop BB0_17 Depth 2
                                        #     Child Loop BB0_20 Depth 2
                                        #     Child Loop BB0_24 Depth 2
                                        #     Child Loop BB0_28 Depth 2
                                        #     Child Loop BB0_33 Depth 2
                                        #     Child Loop BB0_36 Depth 2
                                        #     Child Loop BB0_40 Depth 2
                                        #     Child Loop BB0_43 Depth 2
                                        #     Child Loop BB0_47 Depth 2
                                        #     Child Loop BB0_50 Depth 2
                                        #     Child Loop BB0_54 Depth 2
                                        #     Child Loop BB0_57 Depth 2
                                        #     Child Loop BB0_61 Depth 2
                                        #     Child Loop BB0_64 Depth 2
                                        #     Child Loop BB0_68 Depth 2
                                        #     Child Loop BB0_71 Depth 2
                                        #     Child Loop BB0_75 Depth 2
                                        #     Child Loop BB0_78 Depth 2
                                        #     Child Loop BB0_82 Depth 2
                                        #     Child Loop BB0_85 Depth 2
                                        #     Child Loop BB0_89 Depth 2
                                        #     Child Loop BB0_93 Depth 2
                                        #     Child Loop BB0_98 Depth 2
                                        #     Child Loop BB0_101 Depth 2
	sd	a5, 120(sp)                     # 8-byte Folded Spill
	li	a0, 0
	li	a5, 0
	sd	a1, 128(sp)                     # 8-byte Folded Spill
	slli	a2, a1, 3
	ld	a1, 48(sp)                      # 8-byte Folded Reload
	add	a1, a1, a2
	ld	a1, 0(a1)
	sd	a1, 112(sp)                     # 8-byte Folded Spill
	ld	a1, 56(sp)                      # 8-byte Folded Reload
	add	a1, a1, a2
	ld	a1, 0(a1)
	sd	a1, 104(sp)                     # 8-byte Folded Spill
	ld	a1, 64(sp)                      # 8-byte Folded Reload
	sd	a2, 184(sp)                     # 8-byte Folded Spill
	add	a1, a1, a2
	ld	a1, 0(a1)
	sd	a1, 96(sp)                      # 8-byte Folded Spill
	sd	a4, 136(sp)                     # 8-byte Folded Spill
	sub	t5, s0, a4
	li	a1, -1
	sll	a1, a1, t5
	not	t2, a1
	mv	a1, s6
	mv	a4, s5
.LBB0_4:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a1)
	lw	s0, 0(a4)
	add	a3, a2, s0
	addw	a2, a2, s0
	xor	a2, a2, a3
	seqz	a2, a2
	sll	a2, a2, a0
	or	a5, a5, a2
	addi	a0, a0, 1
	addi	a4, a4, 4
	addi	a1, a1, 4
	bne	a0, a7, .LBB0_4
# %bb.5:                                #   in Loop: Header=BB0_3 Depth=1
	bgeu	s8, s4, .LBB0_7
# %bb.6:                                #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	addi	s0, sp, 2047
	addi	s0, s0, 217
	addi	s8, sp, 1496
	j	.LBB0_10
.LBB0_7:                                #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 2008
	vsetvli	a2, zero, e32, m2, ta, ma
	ld	a4, 200(sp)                     # 8-byte Folded Reload
	mv	s0, s5
	mv	a2, s6
.LBB0_8:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a2)
	vl2re32.v	v28, (s0)
	vadd.vv	v26, v28, v26
	vs2r.v	v26, (a1)
	add	a2, a2, s7
	add	s0, s0, s7
	sub	a4, a4, s1
	add	a1, a1, s7
	bnez	a4, .LBB0_8
# %bb.9:                                #   in Loop: Header=BB0_3 Depth=1
	addi	s0, sp, 2047
	addi	s0, s0, 217
	addi	s8, sp, 1496
	bnez	a0, .LBB0_12
.LBB0_10:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a0, 2
	addi	a0, sp, 2008
	add	a0, a0, a2
	add	a1, s5, a2
	add	a2, a2, s6
.LBB0_11:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a2)
	lw	a4, 0(a1)
	add	a3, a3, a4
	sw	a3, 0(a0)
	addi	a0, a0, 4
	addi	a1, a1, 4
	addi	a2, a2, 4
	bne	a0, s0, .LBB0_11
.LBB0_12:                               #   in Loop: Header=BB0_3 Depth=1
	sd	s6, 144(sp)                     # 8-byte Folded Spill
	sd	s5, 152(sp)                     # 8-byte Folded Spill
	li	a0, 0
	li	s6, 0
	slti	a1, t5, 64
	addi	a1, a1, -1
	or	s5, a1, t2
	addi	a1, sp, 2008
	mv	a2, s11
.LBB0_13:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a1)
	lw	a4, 0(a2)
	add	s0, a3, a4
	addw	a3, a3, a4
	xor	a3, a3, s0
	seqz	a3, a3
	sll	a3, a3, a0
	or	s6, a3, s6
	addi	a0, a0, 1
	addi	a2, a2, 4
	addi	a1, a1, 4
	bne	a0, a7, .LBB0_13
# %bb.14:                               #   in Loop: Header=BB0_3 Depth=1
	li	s0, 16
	bgeu	s0, s4, .LBB0_16
# %bb.15:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	j	.LBB0_19
.LBB0_16:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 2008
	addi	a2, sp, 1752
	vsetvli	a3, zero, e32, m2, ta, ma
	ld	a4, 200(sp)                     # 8-byte Folded Reload
	mv	s0, s11
.LBB0_17:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a1)
	vl2re32.v	v28, (s0)
	vadd.vv	v26, v28, v26
	vs2r.v	v26, (a2)
	add	a1, a1, s7
	add	s0, s0, s7
	sub	a4, a4, s1
	add	a2, a2, s7
	bnez	a4, .LBB0_17
# %bb.18:                               #   in Loop: Header=BB0_3 Depth=1
	li	s0, 16
	bnez	a0, .LBB0_21
.LBB0_19:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a0, 2
	addi	a0, sp, 1752
	add	a0, a0, a2
	add	a1, s11, a2
	addi	a3, sp, 2008
	add	a2, a2, a3
.LBB0_20:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a2)
	lw	a4, 0(a1)
	add	a3, a3, a4
	sw	a3, 0(a0)
	addi	a0, a0, 4
	addi	a1, a1, 4
	addi	a2, a2, 4
	bne	a0, s9, .LBB0_20
.LBB0_21:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s0, s4, .LBB0_23
# %bb.22:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	j	.LBB0_26
.LBB0_23:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 1752
	addi	a2, sp, 1496
	vsetvli	a3, zero, e32, m2, ta, ma
	ld	a4, 200(sp)                     # 8-byte Folded Reload
	li	a3, 10
.LBB0_24:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a1)
	vmin.vx	v26, v26, a3
	vs2r.v	v26, (a2)
	add	a1, a1, s7
	sub	a4, a4, s1
	add	a2, a2, s7
	bnez	a4, .LBB0_24
# %bb.25:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a0, .LBB0_30
.LBB0_26:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	add	a0, s8, a1
	addi	a2, sp, 1752
	add	a1, a1, a2
	j	.LBB0_28
.LBB0_27:                               #   in Loop: Header=BB0_28 Depth=2
	sw	a2, 0(a0)
	addi	a0, a0, 4
	addi	a1, a1, 4
	beq	a0, s10, .LBB0_30
.LBB0_28:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a1)
	li	a3, 10
	blt	a2, a3, .LBB0_27
# %bb.29:                               #   in Loop: Header=BB0_28 Depth=2
	li	a2, 10
	j	.LBB0_27
.LBB0_30:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 72(sp)                      # 8-byte Folded Reload
	ld	a1, 184(sp)                     # 8-byte Folded Reload
	add	a0, a0, a1
	ld	a0, 0(a0)
	sd	a0, 88(sp)                      # 8-byte Folded Spill
	ld	a0, 24(sp)                      # 8-byte Folded Reload
	add	a0, a0, a1
	ld	a0, 0(a0)
	sd	a0, 80(sp)                      # 8-byte Folded Spill
	li	a0, 32
	bgeu	a0, s4, .LBB0_32
# %bb.31:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	li	t5, 0
	ld	a3, 192(sp)                     # 8-byte Folded Reload
	j	.LBB0_35
.LBB0_32:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 176(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	vsetvli	a1, zero, e64, m2, ta, ma
	vmv.v.i	v26, 0
	vid.v	v28
	ld	a1, 168(sp)                     # 8-byte Folded Reload
	mv	a2, a6
	vmv.v.i	v30, 0
	ld	a3, 192(sp)                     # 8-byte Folded Reload
.LBB0_33:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v0, (a2)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsne.vx	v0, v0, t6
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v2, v26, 1, v0
	vsll.vv	v0, v2, v28
	vor.vv	v30, v0, v30
	vadd.vx	v28, v28, s2
	sub	a1, a1, s2
	add	a2, a2, t1
	bnez	a1, .LBB0_33
# %bb.34:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v26, v30, v30
	vmv.x.s	t5, v26
	bnez	a0, .LBB0_37
.LBB0_35:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	add	a1, a1, a6
.LBB0_36:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a1)
	xor	a2, a2, t6
	snez	a2, a2
	sll	a2, a2, a0
	or	t5, a2, t5
	addi	a0, a0, 1
	addi	a1, a1, 4
	bne	a0, a7, .LBB0_36
.LBB0_37:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s0, s4, .LBB0_39
# %bb.38:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	j	.LBB0_42
.LBB0_39:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 1240
	vsetvli	a2, zero, e32, m2, ta, ma
	ld	a2, 200(sp)                     # 8-byte Folded Reload
	mv	a4, a6
.LBB0_40:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a4)
	vadd.vi	v26, v26, 1
	vs2r.v	v26, (a1)
	add	a4, a4, s7
	sub	a2, a2, s1
	add	a1, a1, s7
	bnez	a2, .LBB0_40
# %bb.41:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a0, .LBB0_44
.LBB0_42:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	addi	a0, sp, 1240
	add	a0, a0, a1
	add	a1, a1, a6
.LBB0_43:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a1)
	addi	a2, a2, 1
	sw	a2, 0(a0)
	addi	a0, a0, 4
	addi	a1, a1, 4
	bne	a0, s3, .LBB0_43
.LBB0_44:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 32
	bgeu	a0, s4, .LBB0_46
# %bb.45:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	li	t2, 0
	j	.LBB0_49
.LBB0_46:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 176(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	vsetvli	a1, zero, e64, m2, ta, ma
	vmv.v.i	v26, 0
	vid.v	v28
	ld	a1, 168(sp)                     # 8-byte Folded Reload
	mv	a2, a3
	vmv.v.i	v30, 0
.LBB0_47:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v0, (a2)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsne.vx	v0, v0, t6
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v2, v26, 1, v0
	vsll.vv	v0, v2, v28
	vor.vv	v30, v0, v30
	vadd.vx	v28, v28, s2
	sub	a1, a1, s2
	add	a2, a2, t1
	bnez	a1, .LBB0_47
# %bb.48:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v26, v30, v30
	vmv.x.s	t2, v26
	bnez	a0, .LBB0_51
.LBB0_49:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	add	a1, a1, a3
.LBB0_50:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a1)
	xor	a2, a2, t6
	snez	a2, a2
	sll	a2, a2, a0
	or	t2, a2, t2
	addi	a0, a0, 1
	addi	a1, a1, 4
	bne	a0, a7, .LBB0_50
.LBB0_51:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s0, s4, .LBB0_53
# %bb.52:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	j	.LBB0_56
.LBB0_53:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 984
	vsetvli	a2, zero, e32, m2, ta, ma
	ld	a2, 200(sp)                     # 8-byte Folded Reload
	mv	a4, a3
.LBB0_54:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a4)
	vadd.vi	v26, v26, 1
	vs2r.v	v26, (a1)
	add	a4, a4, s7
	sub	a2, a2, s1
	add	a1, a1, s7
	bnez	a2, .LBB0_54
# %bb.55:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a0, .LBB0_58
.LBB0_56:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	addi	a0, sp, 984
	add	a0, a0, a1
	add	a1, a1, a3
.LBB0_57:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a1)
	addi	a2, a2, 1
	sw	a2, 0(a0)
	addi	a0, a0, 4
	addi	a1, a1, 4
	bne	a0, t3, .LBB0_57
.LBB0_58:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 32
	sd	s11, 160(sp)                    # 8-byte Folded Spill
	bgeu	a0, s4, .LBB0_60
# %bb.59:                               #   in Loop: Header=BB0_3 Depth=1
	li	a2, 0
	li	s11, 0
	j	.LBB0_63
.LBB0_60:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 176(sp)                     # 8-byte Folded Reload
	andi	a2, a0, 64
	vsetvli	a0, zero, e64, m2, ta, ma
	vid.v	v26
	vmv.v.i	v28, 0
	addi	a0, sp, 1496
	addi	a4, sp, 1240
	ld	a1, 168(sp)                     # 8-byte Folded Reload
	vmv.v.i	v30, 0
.LBB0_61:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v0, (a0)
	vl1re32.v	v1, (a4)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsle.vv	v0, v1, v0
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v2, v28, 1, v0
	vsll.vv	v0, v2, v26
	vor.vv	v30, v0, v30
	vadd.vx	v26, v26, s2
	add	a0, a0, t1
	sub	a1, a1, s2
	add	a4, a4, t1
	bnez	a1, .LBB0_61
# %bb.62:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v26, v30, v30
	vmv.x.s	s11, v26
	bnez	a2, .LBB0_65
.LBB0_63:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a2, 2
	addi	a0, sp, 1240
	add	a0, a0, a1
	add	a1, a1, s8
.LBB0_64:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a1)
	lw	a4, 0(a0)
	slt	a3, a3, a4
	xori	a3, a3, 1
	sll	a3, a3, a2
	or	s11, a3, s11
	addi	a2, a2, 1
	addi	a0, a0, 4
	addi	a1, a1, 4
	bne	a2, a7, .LBB0_64
.LBB0_65:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 32
	bgeu	a0, s4, .LBB0_67
# %bb.66:                               #   in Loop: Header=BB0_3 Depth=1
	li	a2, 0
	li	a0, 0
	j	.LBB0_70
.LBB0_67:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 176(sp)                     # 8-byte Folded Reload
	andi	a2, a0, 64
	vsetvli	a0, zero, e64, m2, ta, ma
	vmv.v.i	v26, 0
	addi	a0, sp, 1496
	addi	a4, sp, 984
	ld	a1, 168(sp)                     # 8-byte Folded Reload
	addi	a3, sp, 2047
	addi	a3, a3, 225
	vl2r.v	v30, (a3)                       # Unknown-size Folded Reload
	vmv.v.i	v28, 0
.LBB0_68:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v0, (a0)
	vl1re32.v	v1, (a4)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsle.vv	v0, v1, v0
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v2, v26, 1, v0
	vsll.vv	v0, v2, v30
	vor.vv	v28, v0, v28
	vadd.vx	v30, v30, s2
	add	a0, a0, t1
	sub	a1, a1, s2
	add	a4, a4, t1
	bnez	a1, .LBB0_68
# %bb.69:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v26, v28, v28
	vmv.x.s	a0, v26
	bnez	a2, .LBB0_72
.LBB0_70:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a4, a2, 2
	addi	a1, sp, 984
	add	a1, a1, a4
	add	a4, a4, s8
.LBB0_71:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a4)
	lw	s0, 0(a1)
	slt	a3, a3, s0
	xori	a3, a3, 1
	sll	a3, a3, a2
	or	a0, a0, a3
	addi	a2, a2, 1
	addi	a1, a1, 4
	addi	a4, a4, 4
	bne	a2, a7, .LBB0_71
.LBB0_72:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 112(sp)                     # 8-byte Folded Reload
	ld	a2, 104(sp)                     # 8-byte Folded Reload
	and	a1, a1, a2
	ld	a2, 96(sp)                      # 8-byte Folded Reload
	and	a1, a1, a2
	and	a2, s5, a5
	and	a5, a2, s6
	and	a5, a5, a1
	ld	a1, 80(sp)                      # 8-byte Folded Reload
	and	t2, a1, t2
	and	a2, a0, t2
	and	a2, a2, a5
	li	s0, 16
	bgeu	s0, s4, .LBB0_74
# %bb.73:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	ld	s6, 144(sp)                     # 8-byte Folded Reload
	j	.LBB0_77
.LBB0_74:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 728
	vsetvli	a3, zero, e64, m4, ta, ma
	vmv.v.x	v28, a2
	ld	a4, 200(sp)                     # 8-byte Folded Reload
	vmv4r.v	v4, v16
	ld	s6, 144(sp)                     # 8-byte Folded Reload
.LBB0_75:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vsrl.vv	v0, v28, v4
	vand.vi	v24, v0, 1
	vmseq.vi	v0, v24, 0
	vsetvli	zero, zero, e32, m2, ta, ma
	vmerge.vim	v24, v22, 2, v0
	vs2r.v	v24, (a1)
	vsetvli	zero, zero, e64, m4, ta, ma
	vadd.vx	v4, v4, s1
	sub	a4, a4, s1
	add	a1, a1, s7
	bnez	a4, .LBB0_75
# %bb.76:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a0, .LBB0_79
.LBB0_77:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	addi	a3, sp, 728
	add	a1, a1, a3
.LBB0_78:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	srl	a3, a2, a0
	andi	a3, a3, 1
	seqz	a3, a3
	addi	a3, a3, 1
	sw	a3, 0(a1)
	addi	a0, a0, 1
	addi	a1, a1, 4
	bne	a0, a7, .LBB0_78
.LBB0_79:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s0, s4, .LBB0_81
# %bb.80:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	j	.LBB0_84
.LBB0_81:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 472
	vsetvli	a3, zero, e64, m4, ta, ma
	vmv.v.x	v28, a2
	ld	a4, 200(sp)                     # 8-byte Folded Reload
	vmv4r.v	v4, v16
.LBB0_82:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vsrl.vv	v24, v28, v4
	vand.vi	v24, v24, 1
	vmseq.vi	v0, v24, 0
	vsetvli	zero, zero, e32, m2, ta, ma
	vmerge.vim	v24, v20, 3, v0
	vs2r.v	v24, (a1)
	vsetvli	zero, zero, e64, m4, ta, ma
	vadd.vx	v4, v4, s1
	sub	a4, a4, s1
	add	a1, a1, s7
	bnez	a4, .LBB0_82
# %bb.83:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a0, .LBB0_86
.LBB0_84:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	addi	a3, sp, 472
	add	a1, a1, a3
.LBB0_85:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	srl	a3, a2, a0
	andi	a3, a3, 1
	seqz	a3, a3
	addi	a3, a3, 2
	sw	a3, 0(a1)
	addi	a0, a0, 1
	addi	a1, a1, 4
	bne	a0, a7, .LBB0_85
.LBB0_86:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 88(sp)                      # 8-byte Folded Reload
	and	a2, a0, t5
	bgeu	s0, s4, .LBB0_88
# %bb.87:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	j	.LBB0_91
.LBB0_88:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	and	a1, a2, a5
	and	a3, s11, a1
	addi	a1, sp, 216
	vsetvli	a4, zero, e64, m4, ta, ma
	vmv.v.x	v28, a3
	ld	a4, 200(sp)                     # 8-byte Folded Reload
	vmv4r.v	v4, v16
.LBB0_89:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vsrl.vv	v24, v28, v4
	vand.vi	v24, v24, 1
	vmseq.vi	v0, v24, 0
	vmerge.vvm	v24, v12, v8, v0
	vsll.vi	v0, v4, 2
	vadd.vv	v24, v24, v0
	vsetvli	zero, zero, e32, m2, ta, ma
	vluxei64.v	v0, (zero), v24
	vs2r.v	v0, (a1)
	vsetvli	zero, zero, e64, m4, ta, ma
	vadd.vx	v4, v4, s1
	sub	a4, a4, s1
	add	a1, a1, s7
	bnez	a4, .LBB0_89
# %bb.90:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a0, .LBB0_95
.LBB0_91:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	j	.LBB0_93
.LBB0_92:                               #   in Loop: Header=BB0_93 Depth=2
	add	a4, a4, a1
	lw	a3, 0(a4)
	add	a4, t0, a1
	sw	a3, 0(a4)
	addi	a0, a0, 1
	addi	a1, a1, 4
	beq	a0, a7, .LBB0_95
.LBB0_93:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	sll	a3, ra, a0
	and	a3, s5, a3
	and	a4, a2, a5
	and	a4, a4, s11
	and	a3, a3, a4
	addi	a4, sp, 472
	beqz	a3, .LBB0_92
# %bb.94:                               #   in Loop: Header=BB0_93 Depth=2
	addi	a4, sp, 728
	j	.LBB0_92
.LBB0_95:                               #   in Loop: Header=BB0_3 Depth=1
	and	a0, t2, a5
	and	a0, a0, a2
	ld	a1, 32(sp)                      # 8-byte Folded Reload
	ld	a2, 184(sp)                     # 8-byte Folded Reload
	add	a1, a1, a2
	sd	a0, 0(a1)
	li	s8, 16
	bgeu	s0, s4, .LBB0_97
# %bb.96:                               #   in Loop: Header=BB0_3 Depth=1
	li	a0, 0
	ld	s0, 40(sp)                      # 8-byte Folded Reload
	ld	s11, 160(sp)                    # 8-byte Folded Reload
	ld	s5, 152(sp)                     # 8-byte Folded Reload
	ld	a4, 136(sp)                     # 8-byte Folded Reload
	ld	a3, 192(sp)                     # 8-byte Folded Reload
	ld	a5, 120(sp)                     # 8-byte Folded Reload
	j	.LBB0_100
.LBB0_97:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a0, 208(sp)                     # 8-byte Folded Reload
	andi	a0, a0, 64
	addi	a1, sp, 216
	ld	a2, 200(sp)                     # 8-byte Folded Reload
	ld	a5, 120(sp)                     # 8-byte Folded Reload
	mv	a4, a5
	ld	s0, 40(sp)                      # 8-byte Folded Reload
	ld	s11, 160(sp)                    # 8-byte Folded Reload
	ld	s5, 152(sp)                     # 8-byte Folded Reload
	ld	a3, 192(sp)                     # 8-byte Folded Reload
.LBB0_98:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v24, (a1)
	vs2r.v	v24, (a4)
	add	a1, a1, s7
	sub	a2, a2, s1
	add	a4, a4, s7
	bnez	a2, .LBB0_98
# %bb.99:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a4, 136(sp)                     # 8-byte Folded Reload
	bnez	a0, .LBB0_2
.LBB0_100:                              #   in Loop: Header=BB0_3 Depth=1
	slli	a1, a0, 2
	add	a1, a1, t0
	add	a0, a0, a4
	slli	a0, a0, 2
	ld	a2, 16(sp)                      # 8-byte Folded Reload
	add	a0, a0, a2
.LBB0_101:                              #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a1)
	sw	a2, 0(a0)
	addi	a1, a1, 4
	addi	a0, a0, 4
	bne	a1, t4, .LBB0_101
	j	.LBB0_2
.LBB0_102:
	csrr	a0, vlenb
	slli	a0, a0, 1
	add	sp, sp, a0
	addi	sp, sp, 1888
	ld	ra, 488(sp)                     # 8-byte Folded Reload
	ld	s0, 480(sp)                     # 8-byte Folded Reload
	ld	s1, 472(sp)                     # 8-byte Folded Reload
	ld	s2, 464(sp)                     # 8-byte Folded Reload
	ld	s3, 456(sp)                     # 8-byte Folded Reload
	ld	s4, 448(sp)                     # 8-byte Folded Reload
	ld	s5, 440(sp)                     # 8-byte Folded Reload
	ld	s6, 432(sp)                     # 8-byte Folded Reload
	ld	s7, 424(sp)                     # 8-byte Folded Reload
	ld	s8, 416(sp)                     # 8-byte Folded Reload
	ld	s9, 408(sp)                     # 8-byte Folded Reload
	ld	s10, 400(sp)                    # 8-byte Folded Reload
	ld	s11, 392(sp)                    # 8-byte Folded Reload
	addi	sp, sp, 496
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
