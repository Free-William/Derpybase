	.text
	.file	"larger-count.c"
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.local  	i32, i32, i32, i32, v128, i32, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, i64, i64, i32
# %bb.0:
	block   	
	local.get	4
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	i32.const	0
	local.set	8
	local.get	4
	local.set	9
	i32.const	0
	local.set	10
.LBB0_2:                                # =>This Inner Loop Header: Depth=1
	loop    	                                # label1:
	local.get	2
	local.get	10
	i32.add 
	local.tee	11
	i32.const	16
	i32.add 
	v128.load	0:p2align=2
	local.set	12
	local.get	0
	local.get	10
	i32.add 
	local.tee	13
	i32.const	16
	i32.add 
	v128.load	0:p2align=2
	local.set	14
	local.get	11
	i32.const	32
	i32.add 
	v128.load	0:p2align=2
	local.set	15
	local.get	13
	i32.const	32
	i32.add 
	v128.load	0:p2align=2
	local.set	16
	local.get	11
	i32.const	48
	i32.add 
	v128.load	0:p2align=2
	local.set	17
	local.get	13
	i32.const	48
	i32.add 
	v128.load	0:p2align=2
	local.set	18
	local.get	11
	i32.const	64
	i32.add 
	v128.load	0:p2align=2
	local.set	19
	local.get	13
	i32.const	64
	i32.add 
	v128.load	0:p2align=2
	local.set	20
	local.get	11
	i32.const	80
	i32.add 
	v128.load	0:p2align=2
	local.set	21
	local.get	13
	i32.const	80
	i32.add 
	v128.load	0:p2align=2
	local.set	22
	local.get	11
	i32.const	96
	i32.add 
	v128.load	0:p2align=2
	local.set	23
	local.get	13
	i32.const	96
	i32.add 
	v128.load	0:p2align=2
	local.set	24
	local.get	11
	i32.const	112
	i32.add 
	v128.load	0:p2align=2
	local.set	25
	local.get	13
	i32.const	112
	i32.add 
	v128.load	0:p2align=2
	local.set	26
	local.get	11
	i32.const	128
	i32.add 
	v128.load	0:p2align=2
	local.set	27
	local.get	13
	i32.const	128
	i32.add 
	v128.load	0:p2align=2
	local.set	28
	local.get	11
	i32.const	144
	i32.add 
	v128.load	0:p2align=2
	local.set	29
	local.get	13
	i32.const	144
	i32.add 
	v128.load	0:p2align=2
	local.set	30
	local.get	11
	i32.const	160
	i32.add 
	v128.load	0:p2align=2
	local.set	31
	local.get	13
	i32.const	160
	i32.add 
	v128.load	0:p2align=2
	local.set	32
	local.get	11
	i32.const	176
	i32.add 
	v128.load	0:p2align=2
	local.set	33
	local.get	13
	i32.const	176
	i32.add 
	v128.load	0:p2align=2
	local.set	34
	local.get	11
	i32.const	192
	i32.add 
	v128.load	0:p2align=2
	local.set	35
	local.get	13
	i32.const	192
	i32.add 
	v128.load	0:p2align=2
	local.set	36
	local.get	11
	i32.const	208
	i32.add 
	v128.load	0:p2align=2
	local.set	37
	local.get	13
	i32.const	208
	i32.add 
	v128.load	0:p2align=2
	local.set	38
	local.get	11
	i32.const	224
	i32.add 
	v128.load	0:p2align=2
	local.set	39
	local.get	13
	i32.const	224
	i32.add 
	v128.load	0:p2align=2
	local.set	40
	local.get	11
	i32.const	240
	i32.add 
	v128.load	0:p2align=2
	local.set	41
	local.get	13
	i32.const	240
	i32.add 
	v128.load	0:p2align=2
	local.set	42
	local.get	3
	i64.load	0
	local.set	43
	local.get	1
	i64.load	0
	local.set	44
	local.get	7
	local.get	10
	i32.add 
	local.tee	45
	local.get	13
	v128.load	0:p2align=2
	local.get	11
	v128.load	0:p2align=2
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	240
	i32.add 
	local.get	42
	local.get	41
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	224
	i32.add 
	local.get	40
	local.get	39
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	208
	i32.add 
	local.get	38
	local.get	37
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	192
	i32.add 
	local.get	36
	local.get	35
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	176
	i32.add 
	local.get	34
	local.get	33
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	160
	i32.add 
	local.get	32
	local.get	31
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	144
	i32.add 
	local.get	30
	local.get	29
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	128
	i32.add 
	local.get	28
	local.get	27
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	112
	i32.add 
	local.get	26
	local.get	25
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	96
	i32.add 
	local.get	24
	local.get	23
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	80
	i32.add 
	local.get	22
	local.get	21
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	64
	i32.add 
	local.get	20
	local.get	19
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	48
	i32.add 
	local.get	18
	local.get	17
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	32
	i32.add 
	local.get	16
	local.get	15
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	45
	i32.const	16
	i32.add 
	local.get	14
	local.get	12
	i32x4.max_s
	v128.store	0:p2align=2
	local.get	6
	local.get	43
	local.get	44
	i64.const	-1
	i64.const	-1
	local.get	9
	i64.extend_i32_u
	i64.shl 
	i64.const	-1
	i64.xor 
	local.get	9
	i32.const	63
	i32.gt_s
	i64.select
	i64.and 
	i64.and 
	i64.store	0
	local.get	9
	i32.const	-64
	i32.add 
	local.set	9
	local.get	10
	i32.const	256
	i32.add 
	local.set	10
	local.get	1
	i32.const	8
	i32.add 
	local.set	1
	local.get	3
	i32.const	8
	i32.add 
	local.set	3
	local.get	6
	i32.const	8
	i32.add 
	local.set	6
	local.get	8
	i32.const	64
	i32.add 
	local.tee	8
	local.get	4
	i32.lt_s
	br_if   	0                               # 0: up to label1
.LBB0_3:
	end_loop
	end_block                               # label0:
                                        # fallthrough-return
	end_function
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	.custom_section.producers,"",@
	.int8	1
	.int8	12
	.ascii	"processed-by"
	.int8	1
	.int8	12
	.ascii	"Ubuntu clang"
	.int8	17
	.ascii	"18.1.3 (1ubuntu1)"
	.section	.text.derpish,"",@
	.section	.custom_section.target_features,"",@
	.int8	3
	.int8	43
	.int8	15
	.ascii	"mutable-globals"
	.int8	43
	.int8	8
	.ascii	"sign-ext"
	.int8	43
	.int8	7
	.ascii	"simd128"
	.section	.text.derpish,"",@
