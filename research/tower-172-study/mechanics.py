import json,sys
from pathlib import Path
p=Path(sys.argv[1]); audit=json.loads(p.read_text())
def equilibrate(forces,x1,x2):
 total=sum(y for x,y in forces)
 R2=sum((x-x1)*y for x,y in forces)/(x2-x1); R1=total-R2
 return dict(left_N=R1,right_N=R2,reaction_sum_N=R1+R2,moment_residual_Nmm=R2*(x2-x1)-sum((x-x1)*y for x,y in forces),compression_only=R1>=0 and R2>=0)
audit['concept_loads']={
 'disclaimer':'寸法確認用模型の仮想静力学。耐荷重・施工・歴史的根拠ではない。単純支持で鉛直集中荷重のみ。梁や継手の剛性、梯子上下の力の分配、たわみ、強度、水平・動荷重をモデル化していない。',
 'top_bracket_reduced':{'description':'既存ブラケットに仮に鉛直 1000 N だけが到達する場合。梯子系全体に1000 Nが加わったときの実反力ではない。','load_x_mm':490,'fictional_load_N':1000,'support_x_mm':[123.5,776.5],**equilibrate([(490,1000)],123.5,776.5)},
 'lower_floor_reduced':{'description':'中央 x=0 の床荷重が1本の根太へ全て届くと仮定した左右大引への配分。下の3つずつの束石への配分は不定。','load_x_mm':0,'fictional_load_N':1000,'support_x_mm':[-450,938],**equilibrate([(0,1000)],-450,938)},
 'outside_seat_negative_control':equilibrate([(0,1000)],123.5,776.5),
}
assert audit['concept_loads']['top_bracket_reduced']['compression_only']
assert not audit['concept_loads']['outside_seat_negative_control']['compression_only']
p.write_text(json.dumps(audit,indent=2,ensure_ascii=False)+'\n')
