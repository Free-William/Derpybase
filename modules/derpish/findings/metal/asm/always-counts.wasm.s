	.text
	.file	"always-counts.c"
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.local  	i32, i64, i64, i64, i64, v128, v128, i32, i64, v128, i64
# %bb.0:
	block   	
	local.get	2
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	local.get	2
	i32.const	-1
	i32.add 
	i32.const	6
	i32.shr_u
	local.set	6
	local.get	2
	i64.extend_i32_u
	local.set	7
	i64.const	0
	local.set	8
	block   	
	block   	
	local.get	2
	i32.const	65
	i32.ge_u
	br_if   	0                               # 0: down to label2
# %bb.2:
	i64.const	0
	local.set	9
	br      	1                               # 1: down to label1
.LBB0_3:
	end_block                               # label2:
	i64.const	0
	local.set	9
	local.get	3
	local.get	4
	i32.sub 
	i32.const	16
	i32.lt_u
	br_if   	0                               # 0: down to label1
# %bb.4:
	local.get	6
	i32.const	1
	i32.add 
	i64.extend_i32_u
	local.tee	10
	i64.const	134217726
	i64.and 
	local.tee	8
	i64.const	6
	i64.shl 
	local.set	9
	local.get	7
	i64x2.splat
	local.set	11
	v128.const	0, 64
	local.set	12
	local.get	3
	local.set	2
	local.get	4
	local.set	13
	local.get	8
	local.set	14
.LBB0_5:                                # =>This Inner Loop Header: Depth=1
	loop    	                                # label3:
	local.get	13
	v128.const	-1, -1
	i64.const	-1
	local.get	11
	local.get	12
	i64x2.sub
	local.tee	15
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	i64.const	-1
	local.get	15
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	v128.not
	local.get	15
	v128.const	63, 63
	i64x2.gt_s
	v128.bitselect
	local.tee	15
	v128.store	0:p2align=3
	local.get	2
	local.get	15
	v128.store	0:p2align=3
	local.get	2
	i32.const	16
	i32.add 
	local.set	2
	local.get	13
	i32.const	16
	i32.add 
	local.set	13
	local.get	12
	v128.const	128, 128
	i64x2.add
	local.set	12
	local.get	14
	i64.const	-2
	i64.add 
	local.tee	14
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label3
# %bb.6:
	end_loop
	local.get	8
	local.get	10
	i64.eq  
	br_if   	1                               # 1: down to label0
.LBB0_7:
	end_block                               # label1:
	local.get	6
	i64.extend_i32_u
	local.set	10
	block   	
	block   	
	local.get	6
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label5
# %bb.8:
	local.get	8
	local.set	16
	br      	1                               # 1: down to label4
.LBB0_9:
	end_block                               # label5:
	local.get	4
	local.get	8
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	2
	i32.add 
	i64.const	-1
	i64.const	-1
	local.get	7
	local.get	9
	i64.sub 
	local.tee	14
	i64.shl 
	i64.const	-1
	i64.xor 
	local.get	14
	i64.const	63
	i64.gt_s
	i64.select
	local.tee	14
	i64.store	0
	local.get	3
	local.get	2
	i32.add 
	local.get	14
	i64.store	0
	local.get	9
	i64.const	64
	i64.add 
	local.set	9
	local.get	8
	i64.const	1
	i64.or  
	local.set	16
.LBB0_10:
	end_block                               # label4:
	local.get	8
	local.get	10
	i64.eq  
	br_if   	0                               # 0: down to label0
# %bb.11:
	local.get	7
	local.get	9
	i64.sub 
	local.set	14
	local.get	10
	local.get	16
	i64.sub 
	i64.const	1
	i64.add 
	local.set	8
	local.get	3
	local.get	16
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	13
	i32.add 
	local.set	2
	local.get	4
	local.get	13
	i32.add 
	local.set	13
.LBB0_12:                               # =>This Inner Loop Header: Depth=1
	loop    	                                # label6:
	local.get	13
	i64.const	-1
	i64.const	-1
	local.get	14
	i64.shl 
	i64.const	-1
	i64.xor 
	local.get	14
	i64.const	63
	i64.gt_s
	i64.select
	local.tee	9
	i64.store	0
	local.get	2
	local.get	9
	i64.store	0
	local.get	13
	i32.const	8
	i32.add 
	i64.const	-1
	i64.const	-1
	local.get	14
	i64.const	-64
	i64.add 
	local.tee	9
	i64.shl 
	i64.const	-1
	i64.xor 
	local.get	9
	i64.const	63
	i64.gt_s
	i64.select
	local.tee	9
	i64.store	0
	local.get	2
	i32.const	8
	i32.add 
	local.get	9
	i64.store	0
	local.get	14
	i64.const	-128
	i64.add 
	local.set	14
	local.get	2
	i32.const	16
	i32.add 
	local.set	2
	local.get	13
	i32.const	16
	i32.add 
	local.set	13
	local.get	8
	i64.const	-2
	i64.add 
	local.tee	8
	i64.eqz
	i32.eqz
	br_if   	0                               # 0: up to label6
.LBB0_13:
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
