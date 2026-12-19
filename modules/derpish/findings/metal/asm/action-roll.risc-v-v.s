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
	addi	sp, sp, -1856
	csrr	t0, vlenb
	slli	t0, t0, 1
	sub	sp, sp, t0
	csrr	t0, vlenb
	slli	t0, t0, 1
	add	t0, t0, sp
	lui	t1, 1
	add	t0, t0, t1
	ld	s1, -1728(t0)
	sd	a7, 80(sp)                      # 8-byte Folded Spill
	sd	a5, 72(sp)                      # 8-byte Folded Spill
	sd	a3, 64(sp)                      # 8-byte Folded Spill
	sd	a1, 56(sp)                      # 8-byte Folded Spill
	sd	s1, 152(sp)                     # 8-byte Folded Spill
	blez	s1, .LBB0_84
# %bb.1:
	mv	t0, a4
	mv	t2, a2
	li	t1, 0
	li	s2, 0
	csrr	a1, vlenb
	slli	a1, a1, 1
	add	a1, a1, sp
	lui	a2, 1
	add	a1, a1, a2
	ld	a2, -1704(a1)
	csrr	a1, vlenb
	slli	a1, a1, 1
	add	a1, a1, sp
	lui	a3, 1
	add	a1, a1, a3
	ld	a1, -1712(a1)
	sd	a1, 48(sp)                      # 8-byte Folded Spill
	csrr	a1, vlenb
	slli	a1, a1, 1
	add	a1, a1, sp
	add	a1, a1, a3
	ld	a1, -1736(a1)
	sd	a1, 40(sp)                      # 8-byte Folded Spill
	csrr	a1, vlenb
	slli	a1, a1, 1
	add	a1, a1, sp
	add	a1, a1, a3
	ld	t6, -1744(a1)
	csrr	s7, vlenb
	srli	s4, s7, 3
	addi	a3, sp, 440
	vsetvli	a1, zero, e64, m4, ta, ma
	vmv.v.x	v8, a3
	addi	a1, sp, 696
	vmv.v.x	v12, a1
	slli	s0, s7, 1
	li	a1, 124
	mul	a1, s4, a1
	sd	a1, 176(sp)                     # 8-byte Folded Spill
	andi	a1, a1, 64
	sd	a1, 168(sp)                     # 8-byte Folded Spill
	srli	s1, s7, 1
	addi	s8, sp, 2047
	addi	s8, s8, 185
	addi	s9, sp, 1976
	addi	s10, sp, 1720
	addi	s11, sp, 1464
	addi	ra, sp, 1208
	li	a1, 126
	mul	a1, s4, a1
	sd	a1, 32(sp)                      # 8-byte Folded Spill
	andi	a1, a1, 64
	sd	a1, 24(sp)                      # 8-byte Folded Spill
	srli	t3, s7, 2
	addi	t4, sp, 440
	li	s6, 16
	vid.v	v16
	vsetvli	zero, zero, e32, m2, ta, ma
	vmv.v.i	v20, 2
	vmv.v.i	v22, 1
	vsetvli	a1, zero, e64, m2, ta, ma
	vid.v	v24
	addi	a1, sp, 2047
	addi	a1, a1, 193
	vs2r.v	v24, (a1)                       # Unknown-size Folded Spill
	li	s5, 64
	li	t5, 1
	addi	a7, sp, 184
	li	s3, 10
	sd	a2, 16(sp)                      # 8-byte Folded Spill
	mv	a5, a2
	j	.LBB0_3
.LBB0_2:                                #   in Loop: Header=BB0_3 Depth=1
	addi	s2, s2, 1
	addi	t1, t1, 64
	addi	a0, a0, 256
	addi	t2, t2, 256
	addi	t0, t0, 256
	addi	a6, a6, 256
	addi	t6, t6, 256
	addi	a5, a5, 256
	ld	a1, 152(sp)                     # 8-byte Folded Reload
	bge	t1, a1, .LBB0_84
.LBB0_3:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_6 Depth 2
                                        #     Child Loop BB0_9 Depth 2
                                        #     Child Loop BB0_13 Depth 2
                                        #     Child Loop BB0_16 Depth 2
                                        #     Child Loop BB0_20 Depth 2
                                        #     Child Loop BB0_24 Depth 2
                                        #     Child Loop BB0_29 Depth 2
                                        #     Child Loop BB0_32 Depth 2
                                        #     Child Loop BB0_36 Depth 2
                                        #     Child Loop BB0_39 Depth 2
                                        #     Child Loop BB0_43 Depth 2
                                        #     Child Loop BB0_46 Depth 2
                                        #     Child Loop BB0_50 Depth 2
                                        #     Child Loop BB0_53 Depth 2
                                        #     Child Loop BB0_57 Depth 2
                                        #     Child Loop BB0_60 Depth 2
                                        #     Child Loop BB0_64 Depth 2
                                        #     Child Loop BB0_67 Depth 2
                                        #     Child Loop BB0_71 Depth 2
                                        #     Child Loop BB0_75 Depth 2
                                        #     Child Loop BB0_80 Depth 2
                                        #     Child Loop BB0_83 Depth 2
	sd	a5, 112(sp)                     # 8-byte Folded Spill
	bgeu	s6, s4, .LBB0_5
# %bb.4:                                #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	j	.LBB0_8
.LBB0_5:                                #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a3, sp, 1976
	vsetvli	a2, zero, e32, m2, ta, ma
	ld	a2, 168(sp)                     # 8-byte Folded Reload
	mv	a4, t2
	mv	a5, a0
.LBB0_6:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a5)
	vl2re32.v	v28, (a4)
	vadd.vv	v26, v28, v26
	vs2r.v	v26, (a3)
	add	a5, a5, s0
	add	a4, a4, s0
	sub	a2, a2, s1
	add	a3, a3, s0
	bnez	a2, .LBB0_6
# %bb.7:                                #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_10
.LBB0_8:                                #   in Loop: Header=BB0_3 Depth=1
	slli	a3, a1, 2
	addi	a1, sp, 1976
	add	a1, a1, a3
	add	a2, t2, a3
	add	a3, a3, a0
.LBB0_9:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a4, 0(a3)
	lw	a5, 0(a2)
	add	a4, a4, a5
	sw	a4, 0(a1)
	addi	a1, a1, 4
	addi	a2, a2, 4
	addi	a3, a3, 4
	bne	a1, s8, .LBB0_9
.LBB0_10:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s6, s4, .LBB0_12
# %bb.11:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	j	.LBB0_15
.LBB0_12:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a3, sp, 1976
	addi	a4, sp, 1720
	vsetvli	a2, zero, e32, m2, ta, ma
	ld	a2, 168(sp)                     # 8-byte Folded Reload
	mv	a5, t0
.LBB0_13:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a3)
	vl2re32.v	v28, (a5)
	vadd.vv	v26, v28, v26
	vs2r.v	v26, (a4)
	add	a3, a3, s0
	add	a5, a5, s0
	sub	a2, a2, s1
	add	a4, a4, s0
	bnez	a2, .LBB0_13
# %bb.14:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_17
.LBB0_15:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a3, a1, 2
	addi	a1, sp, 1720
	add	a1, a1, a3
	add	a2, t0, a3
	addi	a4, sp, 1976
	add	a3, a3, a4
.LBB0_16:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a4, 0(a3)
	lw	a5, 0(a2)
	add	a4, a4, a5
	sw	a4, 0(a1)
	addi	a1, a1, 4
	addi	a2, a2, 4
	addi	a3, a3, 4
	bne	a1, s9, .LBB0_16
.LBB0_17:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s6, s4, .LBB0_19
# %bb.18:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	j	.LBB0_22
.LBB0_19:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a2, sp, 1720
	addi	a3, sp, 1464
	vsetvli	a4, zero, e32, m2, ta, ma
	ld	a4, 168(sp)                     # 8-byte Folded Reload
.LBB0_20:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a2)
	vmin.vx	v26, v26, s3
	vs2r.v	v26, (a3)
	add	a2, a2, s0
	sub	a4, a4, s1
	add	a3, a3, s0
	bnez	a4, .LBB0_20
# %bb.21:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_26
.LBB0_22:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a1, 2
	addi	a1, sp, 1464
	add	a1, a1, a2
	addi	a3, sp, 1720
	add	a2, a2, a3
	j	.LBB0_24
.LBB0_23:                               #   in Loop: Header=BB0_24 Depth=2
	sw	a3, 0(a1)
	addi	a1, a1, 4
	addi	a2, a2, 4
	beq	a1, s10, .LBB0_26
.LBB0_24:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a2)
	li	a4, 10
	blt	a3, a4, .LBB0_23
# %bb.25:                               #   in Loop: Header=BB0_24 Depth=2
	li	a3, 10
	j	.LBB0_23
.LBB0_26:                               #   in Loop: Header=BB0_3 Depth=1
	sd	t2, 136(sp)                     # 8-byte Folded Spill
	sd	t0, 144(sp)                     # 8-byte Folded Spill
	slli	t2, s2, 3
	ld	a1, 56(sp)                      # 8-byte Folded Reload
	add	a1, a1, t2
	ld	a1, 0(a1)
	sd	a1, 104(sp)                     # 8-byte Folded Spill
	ld	a1, 64(sp)                      # 8-byte Folded Reload
	add	a1, a1, t2
	ld	a1, 0(a1)
	sd	a1, 96(sp)                      # 8-byte Folded Spill
	ld	a1, 72(sp)                      # 8-byte Folded Reload
	add	a1, a1, t2
	ld	a1, 0(a1)
	sd	a1, 88(sp)                      # 8-byte Folded Spill
	ld	a1, 80(sp)                      # 8-byte Folded Reload
	add	a1, a1, t2
	ld	t0, 0(a1)
	ld	a1, 40(sp)                      # 8-byte Folded Reload
	add	a1, a1, t2
	ld	a1, 0(a1)
	sd	a1, 160(sp)                     # 8-byte Folded Spill
	bgeu	s6, s4, .LBB0_28
# %bb.27:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	j	.LBB0_31
.LBB0_28:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a2, sp, 1208
	vsetvli	a3, zero, e32, m2, ta, ma
	ld	a3, 168(sp)                     # 8-byte Folded Reload
	mv	a4, a6
.LBB0_29:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a4)
	vadd.vi	v26, v26, 1
	vs2r.v	v26, (a2)
	add	a4, a4, s0
	sub	a3, a3, s1
	add	a2, a2, s0
	bnez	a3, .LBB0_29
# %bb.30:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_33
.LBB0_31:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a1, 2
	addi	a1, sp, 1208
	add	a1, a1, a2
	add	a2, a2, a6
.LBB0_32:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a2)
	addi	a3, a3, 1
	sw	a3, 0(a1)
	addi	a1, a1, 4
	addi	a2, a2, 4
	bne	a1, s11, .LBB0_32
.LBB0_33:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s6, s4, .LBB0_35
# %bb.34:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	j	.LBB0_38
.LBB0_35:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a2, sp, 952
	vsetvli	a3, zero, e32, m2, ta, ma
	ld	a3, 168(sp)                     # 8-byte Folded Reload
	mv	a4, t6
.LBB0_36:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v26, (a4)
	vadd.vi	v26, v26, 1
	vs2r.v	v26, (a2)
	add	a4, a4, s0
	sub	a3, a3, s1
	add	a2, a2, s0
	bnez	a3, .LBB0_36
# %bb.37:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_40
.LBB0_38:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a1, 2
	addi	a1, sp, 952
	add	a1, a1, a2
	add	a2, a2, t6
.LBB0_39:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a2)
	addi	a3, a3, 1
	sw	a3, 0(a1)
	addi	a1, a1, 4
	addi	a2, a2, 4
	bne	a1, ra, .LBB0_39
.LBB0_40:                               #   in Loop: Header=BB0_3 Depth=1
	sd	t6, 120(sp)                     # 8-byte Folded Spill
	li	t6, 16
	li	a1, 32
	bgeu	a1, s4, .LBB0_42
# %bb.41:                               #   in Loop: Header=BB0_3 Depth=1
	li	a5, 0
	li	s6, 0
	j	.LBB0_45
.LBB0_42:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 32(sp)                      # 8-byte Folded Reload
	andi	a5, a1, 64
	vsetvli	a1, zero, e64, m2, ta, ma
	vid.v	v26
	vmv.v.i	v28, 0
	addi	a1, sp, 1464
	addi	a3, sp, 1208
	ld	a4, 24(sp)                      # 8-byte Folded Reload
	vmv.v.i	v30, 0
.LBB0_43:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v0, (a1)
	vl1re32.v	v1, (a3)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsle.vv	v0, v1, v0
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v2, v28, 1, v0
	vsll.vv	v0, v2, v26
	vor.vv	v30, v0, v30
	vadd.vx	v26, v26, t3
	add	a1, a1, s7
	sub	a4, a4, t3
	add	a3, a3, s7
	bnez	a4, .LBB0_43
# %bb.44:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v26, v30, v30
	vmv.x.s	s6, v26
	bnez	a5, .LBB0_47
.LBB0_45:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a3, a5, 2
	addi	a1, sp, 1208
	add	a1, a1, a3
	addi	a2, sp, 1464
	add	a3, a3, a2
.LBB0_46:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a3)
	lw	a4, 0(a1)
	slt	a2, a2, a4
	xori	a2, a2, 1
	sll	a2, a2, a5
	or	s6, a2, s6
	addi	a5, a5, 1
	addi	a1, a1, 4
	addi	a3, a3, 4
	bne	a5, s5, .LBB0_46
.LBB0_47:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 32
	sd	s2, 128(sp)                     # 8-byte Folded Spill
	bgeu	a1, s4, .LBB0_49
# %bb.48:                               #   in Loop: Header=BB0_3 Depth=1
	li	a5, 0
	li	a1, 0
	j	.LBB0_52
.LBB0_49:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 32(sp)                      # 8-byte Folded Reload
	andi	a5, a1, 64
	vsetvli	a1, zero, e64, m2, ta, ma
	vmv.v.i	v26, 0
	addi	a1, sp, 1464
	addi	a3, sp, 952
	ld	a4, 24(sp)                      # 8-byte Folded Reload
	addi	a2, sp, 2047
	addi	a2, a2, 193
	vl2r.v	v30, (a2)                       # Unknown-size Folded Reload
	vmv.v.i	v28, 0
.LBB0_50:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v0, (a1)
	vl1re32.v	v1, (a3)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsle.vv	v0, v1, v0
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v2, v26, 1, v0
	vsll.vv	v0, v2, v30
	vor.vv	v28, v0, v28
	vadd.vx	v30, v30, t3
	add	a1, a1, s7
	sub	a4, a4, t3
	add	a3, a3, s7
	bnez	a4, .LBB0_50
# %bb.51:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v26, v28, v28
	vmv.x.s	a1, v26
	bnez	a5, .LBB0_54
.LBB0_52:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a4, a5, 2
	addi	a3, sp, 952
	add	a3, a3, a4
	addi	a2, sp, 1464
	add	a4, a4, a2
.LBB0_53:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a2, 0(a4)
	lw	s2, 0(a3)
	slt	a2, a2, s2
	xori	a2, a2, 1
	sll	a2, a2, a5
	or	a1, a1, a2
	addi	a5, a5, 1
	addi	a3, a3, 4
	addi	a4, a4, 4
	bne	a5, s5, .LBB0_53
.LBB0_54:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a2, 152(sp)                     # 8-byte Folded Reload
	sub	a2, a2, t1
	li	a3, -1
	sll	a3, a3, a2
	not	a3, a3
	slti	a2, a2, 64
	addi	a2, a2, -1
	or	a2, a2, a3
	ld	a3, 104(sp)                     # 8-byte Folded Reload
	and	a2, a2, a3
	ld	a3, 96(sp)                      # 8-byte Folded Reload
	ld	a5, 88(sp)                      # 8-byte Folded Reload
	and	a5, a5, a3
	and	a5, a5, a2
	ld	a3, 160(sp)                     # 8-byte Folded Reload
	and	a3, a3, a1
	and	a3, a3, a5
	bgeu	t6, s4, .LBB0_56
# %bb.55:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	j	.LBB0_59
.LBB0_56:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a4, sp, 696
	vsetvli	a2, zero, e64, m4, ta, ma
	vmv.v.x	v28, a3
	ld	a2, 168(sp)                     # 8-byte Folded Reload
	vmv4r.v	v4, v16
.LBB0_57:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vsrl.vv	v0, v28, v4
	vand.vi	v24, v0, 1
	vmseq.vi	v0, v24, 0
	vsetvli	zero, zero, e32, m2, ta, ma
	vmerge.vim	v24, v22, 2, v0
	vs2r.v	v24, (a4)
	vsetvli	zero, zero, e64, m4, ta, ma
	vadd.vx	v4, v4, s1
	sub	a2, a2, s1
	add	a4, a4, s0
	bnez	a2, .LBB0_57
# %bb.58:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_61
.LBB0_59:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a1, 2
	addi	a4, sp, 696
	add	a2, a2, a4
.LBB0_60:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	srl	a4, a3, a1
	andi	a4, a4, 1
	seqz	a4, a4
	addi	a4, a4, 1
	sw	a4, 0(a2)
	addi	a1, a1, 1
	addi	a2, a2, 4
	bne	a1, s5, .LBB0_60
.LBB0_61:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	t6, s4, .LBB0_63
# %bb.62:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	j	.LBB0_66
.LBB0_63:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a4, sp, 440
	vsetvli	a2, zero, e64, m4, ta, ma
	vmv.v.x	v28, a3
	ld	a2, 168(sp)                     # 8-byte Folded Reload
	vmv4r.v	v4, v16
.LBB0_64:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vsrl.vv	v24, v28, v4
	vand.vi	v24, v24, 1
	vmseq.vi	v0, v24, 0
	vsetvli	zero, zero, e32, m2, ta, ma
	vmerge.vim	v24, v20, 3, v0
	vs2r.v	v24, (a4)
	vsetvli	zero, zero, e64, m4, ta, ma
	vadd.vx	v4, v4, s1
	sub	a2, a2, s1
	add	a4, a4, s0
	bnez	a2, .LBB0_64
# %bb.65:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_68
.LBB0_66:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a1, 2
	addi	a4, sp, 440
	add	a2, a2, a4
.LBB0_67:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	srl	a4, a3, a1
	andi	a4, a4, 1
	seqz	a4, a4
	addi	a4, a4, 2
	sw	a4, 0(a2)
	addi	a1, a1, 1
	addi	a2, a2, 4
	bne	a1, s5, .LBB0_67
.LBB0_68:                               #   in Loop: Header=BB0_3 Depth=1
	and	a3, t0, a5
	bgeu	t6, s4, .LBB0_70
# %bb.69:                               #   in Loop: Header=BB0_3 Depth=1
	li	s2, 0
	ld	t6, 120(sp)                     # 8-byte Folded Reload
	j	.LBB0_73
.LBB0_70:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	s2, a1, 64
	and	a2, s6, a3
	addi	a1, sp, 184
	vsetvli	a4, zero, e64, m4, ta, ma
	vmv.v.x	v28, a2
	ld	a4, 168(sp)                     # 8-byte Folded Reload
	vmv4r.v	v4, v16
.LBB0_71:                               #   Parent Loop BB0_3 Depth=1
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
	add	a1, a1, s0
	bnez	a4, .LBB0_71
# %bb.72:                               #   in Loop: Header=BB0_3 Depth=1
	ld	t6, 120(sp)                     # 8-byte Folded Reload
	bnez	s2, .LBB0_77
.LBB0_73:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a1, s2, 2
	j	.LBB0_75
.LBB0_74:                               #   in Loop: Header=BB0_75 Depth=2
	add	a2, a2, a1
	lw	a2, 0(a2)
	add	a4, a7, a1
	sw	a2, 0(a4)
	addi	s2, s2, 1
	addi	a1, a1, 4
	beq	s2, s5, .LBB0_77
.LBB0_75:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	sll	a2, t5, s2
	and	a2, a2, a5
	and	a2, a2, t0
	and	a4, a2, s6
	addi	a2, sp, 440
	beqz	a4, .LBB0_74
# %bb.76:                               #   in Loop: Header=BB0_75 Depth=2
	addi	a2, sp, 696
	j	.LBB0_74
.LBB0_77:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 160(sp)                     # 8-byte Folded Reload
	and	a1, a1, a3
	ld	a2, 48(sp)                      # 8-byte Folded Reload
	add	t2, t2, a2
	sd	a1, 0(t2)
	li	s6, 16
	bgeu	s6, s4, .LBB0_79
# %bb.78:                               #   in Loop: Header=BB0_3 Depth=1
	li	a1, 0
	ld	t0, 144(sp)                     # 8-byte Folded Reload
	ld	t2, 136(sp)                     # 8-byte Folded Reload
	ld	s2, 128(sp)                     # 8-byte Folded Reload
	ld	a5, 112(sp)                     # 8-byte Folded Reload
	j	.LBB0_82
.LBB0_79:                               #   in Loop: Header=BB0_3 Depth=1
	ld	a1, 176(sp)                     # 8-byte Folded Reload
	andi	a1, a1, 64
	addi	a2, sp, 184
	ld	a3, 168(sp)                     # 8-byte Folded Reload
	ld	a5, 112(sp)                     # 8-byte Folded Reload
	mv	a4, a5
	ld	t0, 144(sp)                     # 8-byte Folded Reload
	ld	t2, 136(sp)                     # 8-byte Folded Reload
	ld	s2, 128(sp)                     # 8-byte Folded Reload
.LBB0_80:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl2re32.v	v24, (a2)
	vs2r.v	v24, (a4)
	add	a2, a2, s0
	sub	a3, a3, s1
	add	a4, a4, s0
	bnez	a3, .LBB0_80
# %bb.81:                               #   in Loop: Header=BB0_3 Depth=1
	bnez	a1, .LBB0_2
.LBB0_82:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a2, a1, 2
	add	a2, a2, a7
	add	a1, a1, t1
	slli	a1, a1, 2
	ld	a3, 16(sp)                      # 8-byte Folded Reload
	add	a1, a1, a3
.LBB0_83:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a3, 0(a2)
	sw	a3, 0(a1)
	addi	a2, a2, 4
	addi	a1, a1, 4
	bne	a2, t4, .LBB0_83
	j	.LBB0_2
.LBB0_84:
	csrr	a0, vlenb
	slli	a0, a0, 1
	add	sp, sp, a0
	addi	sp, sp, 1856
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
