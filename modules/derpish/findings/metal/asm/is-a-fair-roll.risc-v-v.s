	.text
	.attribute	4, 16
	.attribute	5, "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zicsr2p0_zifencei2p0_zve32f1p0_zve32x1p0_zve64d1p0_zve64f1p0_zve64x1p0_zvl128b1p0_zvl32b1p0_zvl64b1p0"
	.file	"k.c"
	.globl	derpish                         # -- Begin function derpish
	.p2align	1
	.type	derpish,@function
derpish:                                # @derpish
# %bb.0:
	addi	sp, sp, -144
	sd	ra, 136(sp)                     # 8-byte Folded Spill
	sd	s0, 128(sp)                     # 8-byte Folded Spill
	sd	s1, 120(sp)                     # 8-byte Folded Spill
	sd	s2, 112(sp)                     # 8-byte Folded Spill
	sd	s3, 104(sp)                     # 8-byte Folded Spill
	sd	s4, 96(sp)                      # 8-byte Folded Spill
	sd	s5, 88(sp)                      # 8-byte Folded Spill
	sd	s6, 80(sp)                      # 8-byte Folded Spill
	sd	s7, 72(sp)                      # 8-byte Folded Spill
	sd	s8, 64(sp)                      # 8-byte Folded Spill
	sd	s9, 56(sp)                      # 8-byte Folded Spill
	sd	s10, 48(sp)                     # 8-byte Folded Spill
	sd	s11, 40(sp)                     # 8-byte Folded Spill
	sd	a7, 32(sp)                      # 8-byte Folded Spill
	sd	a5, 24(sp)                      # 8-byte Folded Spill
	sd	a3, 16(sp)                      # 8-byte Folded Spill
	sd	a1, 8(sp)                       # 8-byte Folded Spill
	blez	a6, .LBB0_45
# %bb.1:
	li	s5, 0
	li	a5, 0
	ld	a1, 144(sp)
	sd	a1, 0(sp)                       # 8-byte Folded Spill
	addi	a3, a6, -1
	srli	t1, a3, 6
	csrr	t2, vlenb
	srli	t3, t2, 3
	li	a3, 126
	mul	t4, t3, a3
	andi	t5, t4, 64
	srli	t6, t2, 2
	li	s3, 32
	li	s6, 64
	vsetvli	a3, zero, e64, m2, ta, ma
	vid.v	v8
	vmv.v.i	v10, 0
	j	.LBB0_3
.LBB0_2:                                #   in Loop: Header=BB0_3 Depth=1
	sub	a3, a6, s5
	slti	s1, a3, 64
	li	a1, -1
	sll	a3, a1, a3
	not	a3, a3
	addi	s1, s1, -1
	or	a3, a3, s1
	and	s1, s11, a3
	and	a3, s10, a3
	and	a1, s7, ra
	and	a1, a1, a3
	and	s0, a7, s0
	and	s0, s0, s1
	and	a7, s0, s9
	xor	s1, s1, s0
	or	s1, a7, s1
	and	s1, s1, a1
	xor	a3, a3, a1
	or	a3, a3, s1
	and	a1, a1, a5
	and	a5, s2, s9
	and	a5, a5, s0
	and	a1, a1, a5
	ld	a5, 0(sp)                       # 8-byte Folded Reload
	add	a5, a5, s8
	sd	a3, 0(a5)
	ld	a3, 32(sp)                      # 8-byte Folded Reload
	add	s8, s8, a3
	sd	a1, 0(s8)
	addi	a5, s4, 1
	slli	s5, a5, 6
	addi	a0, a0, 256
	addi	a2, a2, 256
	addi	a4, a4, 256
	beq	s4, t1, .LBB0_45
.LBB0_3:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_6 Depth 2
                                        #     Child Loop BB0_9 Depth 2
                                        #     Child Loop BB0_13 Depth 2
                                        #     Child Loop BB0_16 Depth 2
                                        #     Child Loop BB0_20 Depth 2
                                        #     Child Loop BB0_23 Depth 2
                                        #     Child Loop BB0_27 Depth 2
                                        #     Child Loop BB0_30 Depth 2
                                        #     Child Loop BB0_34 Depth 2
                                        #     Child Loop BB0_37 Depth 2
                                        #     Child Loop BB0_41 Depth 2
                                        #     Child Loop BB0_44 Depth 2
	mv	s4, a5
	bgeu	s3, t3, .LBB0_5
# %bb.4:                                #   in Loop: Header=BB0_3 Depth=1
	li	s0, 0
	li	s7, 0
	j	.LBB0_8
.LBB0_5:                                #   in Loop: Header=BB0_3 Depth=1
	andi	s0, t4, 64
	vmv.v.i	v12, 0
	vid.v	v14
	mv	a5, t5
	mv	s1, a0
	vmv2r.v	v16, v12
.LBB0_6:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v18, (s1)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsgt.vi	v0, v18, 0
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v18, v12, 1, v0
	vsll.vv	v18, v18, v14
	vor.vv	v16, v18, v16
	vadd.vx	v14, v14, t6
	sub	a5, a5, t6
	add	s1, s1, t2
	bnez	a5, .LBB0_6
# %bb.7:                                #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v12, v16, v16
	vmv.x.s	s7, v12
	bnez	s0, .LBB0_10
.LBB0_8:                                #   in Loop: Header=BB0_3 Depth=1
	slli	a3, s0, 2
	add	a3, a3, a0
.LBB0_9:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a5, 0(a3)
	sgtz	a5, a5
	sll	a5, a5, s0
	or	s7, a5, s7
	addi	s0, s0, 1
	addi	a3, a3, 4
	bne	s0, s6, .LBB0_9
.LBB0_10:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s3, t3, .LBB0_12
# %bb.11:                               #   in Loop: Header=BB0_3 Depth=1
	li	s1, 0
	li	ra, 0
	j	.LBB0_15
.LBB0_12:                               #   in Loop: Header=BB0_3 Depth=1
	andi	s1, t4, 64
	mv	a5, t5
	mv	s0, a0
	vmv2r.v	v14, v8
	vmv2r.v	v12, v10
.LBB0_13:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v16, (s0)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsle.vi	v0, v16, 6
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v16, v10, 1, v0
	vsll.vv	v16, v16, v14
	vor.vv	v12, v16, v12
	vadd.vx	v14, v14, t6
	sub	a5, a5, t6
	add	s0, s0, t2
	bnez	a5, .LBB0_13
# %bb.14:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v12, v12, v12
	vmv.x.s	ra, v12
	bnez	s1, .LBB0_17
.LBB0_15:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a3, s1, 2
	add	a3, a3, a0
.LBB0_16:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a5, 0(a3)
	slti	a5, a5, 7
	sll	a5, a5, s1
	or	ra, a5, ra
	addi	s1, s1, 1
	addi	a3, a3, 4
	bne	s1, s6, .LBB0_16
.LBB0_17:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s3, t3, .LBB0_19
# %bb.18:                               #   in Loop: Header=BB0_3 Depth=1
	li	s0, 0
	li	a7, 0
	j	.LBB0_22
.LBB0_19:                               #   in Loop: Header=BB0_3 Depth=1
	andi	s0, t4, 64
	mv	a5, t5
	mv	s1, a2
	vmv2r.v	v14, v8
	vmv2r.v	v12, v10
.LBB0_20:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v16, (s1)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsgt.vi	v0, v16, 0
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v16, v10, 1, v0
	vsll.vv	v16, v16, v14
	vor.vv	v12, v16, v12
	vadd.vx	v14, v14, t6
	sub	a5, a5, t6
	add	s1, s1, t2
	bnez	a5, .LBB0_20
# %bb.21:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v12, v12, v12
	vmv.x.s	a7, v12
	bnez	s0, .LBB0_24
.LBB0_22:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a3, s0, 2
	add	a3, a3, a2
.LBB0_23:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a5, 0(a3)
	sgtz	a5, a5
	sll	a5, a5, s0
	or	a7, a5, a7
	addi	s0, s0, 1
	addi	a3, a3, 4
	bne	s0, s6, .LBB0_23
.LBB0_24:                               #   in Loop: Header=BB0_3 Depth=1
	slli	s8, s4, 3
	ld	a3, 8(sp)                       # 8-byte Folded Reload
	add	a3, a3, s8
	ld	s10, 0(a3)
	ld	a3, 16(sp)                      # 8-byte Folded Reload
	add	a3, a3, s8
	ld	s11, 0(a3)
	ld	a3, 24(sp)                      # 8-byte Folded Reload
	add	a3, a3, s8
	ld	s9, 0(a3)
	bgeu	s3, t3, .LBB0_26
# %bb.25:                               #   in Loop: Header=BB0_3 Depth=1
	li	s1, 0
	li	s0, 0
	j	.LBB0_29
.LBB0_26:                               #   in Loop: Header=BB0_3 Depth=1
	andi	s1, t4, 64
	mv	a5, t5
	mv	s0, a2
	vmv2r.v	v14, v8
	vmv2r.v	v12, v10
.LBB0_27:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v16, (s0)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsle.vi	v0, v16, 10
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v16, v10, 1, v0
	vsll.vv	v16, v16, v14
	vor.vv	v12, v16, v12
	vadd.vx	v14, v14, t6
	sub	a5, a5, t6
	add	s0, s0, t2
	bnez	a5, .LBB0_27
# %bb.28:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v12, v12, v12
	vmv.x.s	s0, v12
	bnez	s1, .LBB0_31
.LBB0_29:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a3, s1, 2
	add	a3, a3, a2
.LBB0_30:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a5, 0(a3)
	slti	a5, a5, 11
	sll	a5, a5, s1
	or	s0, s0, a5
	addi	s1, s1, 1
	addi	a3, a3, 4
	bne	s1, s6, .LBB0_30
.LBB0_31:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s3, t3, .LBB0_33
# %bb.32:                               #   in Loop: Header=BB0_3 Depth=1
	li	t0, 0
	li	s2, 0
	j	.LBB0_36
.LBB0_33:                               #   in Loop: Header=BB0_3 Depth=1
	andi	t0, t4, 64
	mv	a5, t5
	mv	s1, a4
	vmv2r.v	v14, v8
	vmv2r.v	v12, v10
.LBB0_34:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v16, (s1)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsgt.vi	v0, v16, 0
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v16, v10, 1, v0
	vsll.vv	v16, v16, v14
	vor.vv	v12, v16, v12
	vadd.vx	v14, v14, t6
	sub	a5, a5, t6
	add	s1, s1, t2
	bnez	a5, .LBB0_34
# %bb.35:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v12, v12, v12
	vmv.x.s	s2, v12
	bnez	t0, .LBB0_38
.LBB0_36:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a3, t0, 2
	add	a3, a3, a4
.LBB0_37:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a5, 0(a3)
	sgtz	a5, a5
	sll	a5, a5, t0
	or	s2, a5, s2
	addi	t0, t0, 1
	addi	a3, a3, 4
	bne	t0, s6, .LBB0_37
.LBB0_38:                               #   in Loop: Header=BB0_3 Depth=1
	bgeu	s3, t3, .LBB0_40
# %bb.39:                               #   in Loop: Header=BB0_3 Depth=1
	li	s1, 0
	li	a5, 0
	j	.LBB0_43
.LBB0_40:                               #   in Loop: Header=BB0_3 Depth=1
	andi	s1, t4, 64
	mv	a5, t5
	mv	a3, a4
	vmv2r.v	v14, v8
	vmv2r.v	v12, v10
.LBB0_41:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v16, (a3)
	vsetvli	zero, zero, e32, m1, ta, ma
	vmsle.vi	v0, v16, 10
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v16, v10, 1, v0
	vsll.vv	v16, v16, v14
	vor.vv	v12, v16, v12
	vadd.vx	v14, v14, t6
	sub	a5, a5, t6
	add	a3, a3, t2
	bnez	a5, .LBB0_41
# %bb.42:                               #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v12, v12, v12
	vmv.x.s	a5, v12
	bnez	s1, .LBB0_2
.LBB0_43:                               #   in Loop: Header=BB0_3 Depth=1
	slli	a3, s1, 2
	add	a3, a3, a4
.LBB0_44:                               #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	a1, 0(a3)
	slti	a1, a1, 11
	sll	a1, a1, s1
	or	a5, a5, a1
	addi	s1, s1, 1
	addi	a3, a3, 4
	bne	s1, s6, .LBB0_44
	j	.LBB0_2
.LBB0_45:
	ld	ra, 136(sp)                     # 8-byte Folded Reload
	ld	s0, 128(sp)                     # 8-byte Folded Reload
	ld	s1, 120(sp)                     # 8-byte Folded Reload
	ld	s2, 112(sp)                     # 8-byte Folded Reload
	ld	s3, 104(sp)                     # 8-byte Folded Reload
	ld	s4, 96(sp)                      # 8-byte Folded Reload
	ld	s5, 88(sp)                      # 8-byte Folded Reload
	ld	s6, 80(sp)                      # 8-byte Folded Reload
	ld	s7, 72(sp)                      # 8-byte Folded Reload
	ld	s8, 64(sp)                      # 8-byte Folded Reload
	ld	s9, 56(sp)                      # 8-byte Folded Reload
	ld	s10, 48(sp)                     # 8-byte Folded Reload
	ld	s11, 40(sp)                     # 8-byte Folded Reload
	addi	sp, sp, 144
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
