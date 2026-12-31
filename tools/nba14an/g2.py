import sys; sys.argv=['x']; exec(open('g1.py').read().split("if __name__=='__main__'")[0].replace("X=G([U+'x14/common.cba',U+'x14/common_clip.cba'],'>')","X=G([U+'x18/%s.cba'%n for n in ['common','common_containers_warps','common_tags']+['common_clip%d'%i for i in range(10)]],'<')"))
show(X,W,'drb_turn_mdSkill_mdGrd_veer_000_xToVeer_L090_walk__P01')
show(X,W,[n for n in [k[1] for k in X.by] if n.startswith('loco_turn_frontCourt_genNav_mdSkill_strafe_180_to000_run')][0])
