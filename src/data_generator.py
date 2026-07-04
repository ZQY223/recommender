"""
数据生成器 - 生成合成旅游数据集
输出: users.csv, attractions.csv, ratings.csv
"""
import numpy as np
import pandas as pd
import os
from datetime import datetime, timedelta

# ============================================================
# 配置
# ============================================================
NUM_USERS = 2500
NUM_ATTRACTIONS = 800
NUM_RATINGS = 85200
SPARSITY_TARGET = 0.962  # 目标稀疏度

# 中国主要城市
CITIES = [
    '北京', '上海', '广州', '深圳', '成都', '杭州', '南京', '武汉', '西安', '重庆',
    '苏州', '天津', '长沙', '郑州', '东莞', '青岛', '沈阳', '宁波', '昆明', '大连',
    '厦门', '合肥', '佛山', '福州', '哈尔滨', '济南', '温州', '南宁', '长春', '泉州',
    '贵阳', '南昌', '太原', '石家庄', '无锡', '常州', '海口', '乌鲁木齐', '拉萨', '桂林',
    '张家界', '丽江', '三亚', '大理', '黄山', '洛阳', '开封', '承德', '秦皇岛', '烟台'
]

# 景点类型
ATTRACTION_TYPES = ['自然风光', '历史文化', '主题乐园', '美食购物', '户外探险']

# 真实中国景点数据
REAL_ATTRACTIONS = {
    '自然风光': [
        ('九寨沟风景名胜区', '阿坝', '山水如画的人间仙境，翠海叠瀑，彩林雪峰，被誉为"童话世界"'),
        ('张家界国家森林公园', '张家界', '奇峰林立，云海翻涌，被誉为"缩小的仙境，放大的盆景"'),
        ('黄山风景区', '黄山', '五岳归来不看山，黄山归来不看岳。奇松怪石云海温泉四绝'),
        ('桂林漓江风景区', '桂林', '桂林山水甲天下，百里漓江百里画廊，山水如诗如画的自然风光'),
        ('杭州西湖', '杭州', '淡妆浓抹总相宜的人间天堂，西湖十景美不胜收'),
        ('稻城亚丁', '甘孜', '蓝色星球上的最后一片净土，三神山圣湖的绝美风光'),
        ('喀纳斯湖', '阿勒泰', '中国最美湖泊，湖光山色变幻莫测，被誉为"神的后花园"'),
        ('长白山天池', '延边', '中国最大的火山口湖，一池天水碧波荡漾，十六峰环抱'),
        ('黄果树瀑布', '安顺', '亚洲最大瀑布群，飞流直下三千尺的磅礴气势'),
        ('呼伦贝尔大草原', '呼伦贝尔', '世界著名天然牧场，风吹草低见牛羊的壮美画卷'),
        ('茶卡盐湖', '海西', '天空之镜，天地倒映如梦如幻的自然奇观'),
        ('青海湖', '海东', '中国最大内陆咸水湖，碧波万顷油菜花海'),
        ('纳木错', '拉萨', '天湖纳木错，西藏三大圣湖之一，高原明珠'),
        ('三亚亚龙湾', '三亚', '天下第一湾，碧海蓝天白沙滩，热带海滨度假胜地'),
        ('天山天池', '昌吉', '瑶池仙境，雪山倒映湖中，古称"瑶池"'),
        ('泸沽湖', '丽江', '摩梭人的母亲湖，东方女儿国的世外桃源'),
        ('鼓浪屿', '厦门', '海上花园钢琴之岛，万国建筑博览'),
        ('普陀山', '舟山', '海天佛国，观音道场，山海兼胜的佛教圣地'),
        ('武夷山', '南平', '碧水丹山，九曲溪竹筏漂流，世界自然与文化双遗产'),
        ('泰山', '泰安', '五岳独尊，天下第一山，帝王封禅之地'),
        ('华山', '渭南', '奇险天下第一山，长空栈道鹞子翻身'),
        ('峨眉山', '乐山', '峨眉天下秀，金顶云海佛光，普贤菩萨道场'),
        ('庐山', '九江', '匡庐奇秀甲天下，云雾缭绕的避暑胜地'),
        ('雁荡山', '温州', '东南第一山，灵峰夜景，大龙湫飞瀑'),
        ('武当山', '十堰', '亘古无双胜境，天下第一仙山，道教圣地'),
        ('三清山', '上饶', '西太平洋边缘最美丽的花岗岩，道教名山'),
        ('丹霞山', '韶关', '中国红石公园，丹霞地貌命名地'),
        ('可可西里', '玉树', '世界自然遗产，藏羚羊的家园，地球上最后的净土'),
        ('香格里拉普达措', '迪庆', '人间天堂香格里拉，高原湖泊草甸的绝美风光'),
        ('西双版纳热带雨林', '西双版纳', '北回归线上的绿洲，热带雨林与傣族风情'),
        ('崂山', '青岛', '海上第一名山，道教全真派发祥地'),
        ('千岛湖', '杭州', '天下第一秀水，千岛竞秀碧波万顷'),
        ('亚丁牛奶海', '甘孜', '高原上的蓝宝石，神山环抱的圣洁湖泊'),
        ('鸣沙山月牙泉', '酒泉', '沙漠第一泉，沙不填泉泉不涸的千古奇观'),
        ('额济纳胡杨林', '阿拉善', '生而不死一千年，死而不倒一千年，倒而不朽一千年'),
        ('桂林阳朔', '桂林', '桂林山水甲天下，阳朔山水甲桂林'),
        ('梵净山', '铜仁', '天空之城，红云金顶，世界自然遗产'),
        ('扎尕那', '甘南', '藏在深山人未识的世外桃源，人间仙境'),
        ('赛里木湖', '博尔塔拉', '大西洋最后一滴眼泪，天山脚下的蓝宝石'),
        ('德天跨国瀑布', '崇左', '亚洲第一跨国瀑布，中越边境的壮美水帘'),
    ],
    '历史文化': [
        ('故宫博物院', '北京', '世界最大的古代宫殿建筑群，明清两代皇家宫殿，中国古建筑的巅峰之作'),
        ('秦始皇兵马俑', '西安', '世界第八大奇迹，气势恢宏的地下军阵，两千年前的震撼'),
        ('敦煌莫高窟', '酒泉', '世界最大佛教艺术宝库，壁画彩塑跨越千年，丝路明珠'),
        ('长城八达岭', '北京', '世界七大奇迹之一，万里长城永不倒的中华民族象征'),
        ('布达拉宫', '拉萨', '世界屋脊上的宫殿，藏传佛教圣地，藏式建筑瑰宝'),
        ('曲阜三孔', '济宁', '孔庙孔府孔林，儒家文化圣地，东方文化发源地'),
        ('苏州古典园林', '苏州', '咫尺之内再造乾坤，中国园林艺术的最高典范'),
        ('平遥古城', '晋中', '保存最完整的明清古城，票号文化发祥地'),
        ('龙门石窟', '洛阳', '中国石刻艺术最高峰，十万尊佛像的宏伟工程'),
        ('大足石刻', '重庆', '中国晚期石窟艺术的代表作，儒释道三教合一的石刻'),
        ('乐山大佛', '乐山', '世界最大的摩崖石刻佛像，山是一尊佛佛是一座山'),
        ('颐和园', '北京', '中国现存最大的皇家园林，湖光山色尽显皇家气派'),
        ('天坛', '北京', '世界最大祭天建筑群，中国古代建筑的最高成就'),
        ('云冈石窟', '大同', '北魏皇家石窟，佛教艺术中国化的开端'),
        ('明十三陵', '北京', '世界规模最大的皇家陵寝群，明代十三位皇帝长眠之地'),
        ('开封清明上河园', '开封', '依照《清明上河图》复原的宋代历史文化主题公园'),
        ('西安古城墙', '西安', '中国现存规模最大保存最完整的古代城垣'),
        ('南京明孝陵', '南京', '世界文化遗产，明代开国皇帝朱元璋陵寝'),
        ('沈阳故宫', '沈阳', '清初皇宫，中国仅存的两大皇家宫殿建筑群之一'),
        ('福建土楼', '漳州', '世界独一无二的山村民居建筑，客家文化的瑰宝'),
        ('开平碉楼', '江门', '中西合璧的华侨建筑，世界文化遗产'),
        ('遵义会议会址', '遵义', '中国革命历史的转折点，红色旅游经典景区'),
        ('黄帝陵', '延安', '中华民族始祖轩辕黄帝的陵寝，天下第一陵'),
        ('白马寺', '洛阳', '中国第一古刹，佛教传入中国后兴建的第一座寺院'),
        ('大雁塔', '西安', '唐代高僧玄奘藏经处，古都西安的象征'),
        ('岳阳楼', '岳阳', '洞庭天下水岳阳天下楼，先天下之忧而忧'),
        ('黄鹤楼', '武汉', '天下江山第一楼，昔人已乘黄鹤去此地空余黄鹤楼'),
        ('滕王阁', '南昌', '落霞与孤鹜齐飞秋水共长天一色'),
        ('岳麓书院', '长沙', '千年学府，惟楚有材于斯为盛'),
        ('武侯祠', '成都', '三国文化圣地，鞠躬尽瘁死而后已'),
        ('中山陵', '南京', '中国近代伟大的民主革命先行者孙中山先生的陵寝'),
        ('莫愁村', '恩施', '北纬30度上的土家族古村落，民风淳朴文化厚重'),
        ('大理古城', '大理', '风花雪月的大理，白族文化古城'),
        ('凤凰古城', '湘西', '中国最美小城，沱江边的苗族风情古镇'),
        ('周庄古镇', '苏州', '中国第一水乡，小桥流水人家的江南画卷'),
        ('乌镇', '嘉兴', '江南水乡的典范，世界互联网大会永久会址'),
        ('同里古镇', '苏州', '醇正水乡旧时江南，一座活在千年里的古镇'),
        ('宏村', '黄山', '中国画里的乡村，徽派建筑的杰出代表'),
        ('西递', '黄山', '桃花源里人家，徽州古村落的精华'),
        ('台儿庄古城', '枣庄', '天下第一庄，运河文化的活化石'),
    ],
    '主题乐园': [
        ('上海迪士尼乐园', '上海', '中国大陆首座迪士尼主题公园，奇幻童话城堡点亮心中奇梦'),
        ('北京环球影城', '北京', '全球最大的环球影城，沉浸式电影主题娱乐体验'),
        ('广州长隆欢乐世界', '广州', '世界级主题乐园，八项亚洲及世界之最游艺设备'),
        ('深圳欢乐谷', '深圳', '中国最具影响力的主题乐园之一，玛雅水上乐园'),
        ('珠海长隆海洋王国', '珠海', '世界最大的海洋主题乐园，鲸鲨白鲸企鹅齐亮相'),
        ('常州中华恐龙园', '常州', '东方侏罗纪，恐龙文化主题公园的盛宴'),
        ('成都大熊猫繁育研究基地', '成都', '国宝大熊猫的乐园，近距离观赏可爱滚滚'),
        ('大连发现王国', '大连', '东北最大的主题乐园，惊险刺激与童话梦幻并存的王国'),
        ('芜湖方特欢乐世界', '芜湖', '高科技主题乐园，呈现动漫科幻与现实交融的精彩盛宴'),
        ('郑州方特欢乐世界', '郑州', '中原最大的高科技主题公园，飞越极限星际航班'),
        ('宁波方特东方神画', '宁波', '中国传统文化与现代科技完美融合的主题乐园'),
        ('香港迪士尼乐园', '香港', '全球最小的迪士尼却独具特色的梦幻世界'),
        ('武汉欢乐谷', '武汉', '华中地区最大的主题乐园，极速飞车天地双雄'),
        ('重庆欢乐谷', '重庆', '山地版欢乐谷，全国唯一建在山上的主题乐园'),
        ('南京欢乐谷', '南京', '长三角地区新一代大型主题公园'),
        ('青岛方特梦幻王国', '青岛', '海滨城市的科技主题乐园，飞越极限经典项目'),
        ('哈尔滨冰雪大世界', '哈尔滨', '世界最大的冰雪主题公园，冰雕雪雕晶莹剔透'),
        ('横店影视城', '金华', '中国好莱坞，全球规模最大的影视拍摄基地'),
        ('无锡三国水浒城', '无锡', '央视影视拍摄基地，穿越千年回到三国水浒时代'),
        ('上海海昌海洋公园', '上海', '世界级海洋公园，虎鲸科普秀精彩绝伦'),
    ],
    '美食购物': [
        ('北京王府井大街', '北京', '中华第一商业街，百年老字号与时尚名店交相辉映'),
        ('上海南京路步行街', '上海', '中国第一商业街，购物天堂十里洋场'),
        ('广州北京路步行街', '广州', '千年古道百年商圈，广府美食购物天堂'),
        ('成都春熙路', '成都', '百年金街时尚地标，美女美食天府之窗'),
        ('重庆解放碑步行街', '重庆', '购物中心潮流聚集地，山城最繁华的核心商圈'),
        ('西安回民街', '西安', '西北风情美食街区，羊肉泡馍肉夹馍凉皮应有尽有'),
        ('南京夫子庙', '南京', '六朝金粉地十里秦淮河，美食购物与历史文化交融'),
        ('长沙黄兴路步行街', '长沙', '长沙最繁华的商业中心，剁椒鱼头臭豆腐口味虾'),
        ('武汉户部巷', '武汉', '汉味小吃第一巷，热干面鸭脖子豆皮的饕餮盛宴'),
        ('深圳东门步行街', '深圳', '深圳最老牌的商业步行街，美食购物应有尽有'),
        ('厦门中山路', '厦门', '南洋骑楼建筑群中的商业街，沙茶面土笋冻海蛎煎'),
        ('成都宽窄巷子', '成都', '老成都底片新都市客厅，川西民居与精致美食的完美融合'),
        ('杭州河坊街', '杭州', '南宋御街清河坊，杭帮菜与西湖龙井的美味邂逅'),
        ('苏州观前街', '苏州', '姑苏第一街，苏式糕点太湖三白的味蕾之旅'),
        ('天津古文化街', '天津', '津门故里美食聚集地，狗不理包子十八街麻花'),
        ('哈尔滨中央大街', '哈尔滨', '亚洲最长的步行街，俄式西餐与马迭尔冰棍'),
        ('丽江古城四方街', '丽江', '世界遗产中的美食购物天堂，纳西风情手工艺品'),
        ('青岛啤酒街', '青岛', '登州路啤酒街，青岛啤酒发源地海鲜烧烤一条街'),
        ('西安大唐不夜城', '西安', '大唐盛世再现，步行街区集美食购物演艺于一体'),
        ('昆明南屏步行街', '昆明', '春城最繁华的商业中心，过桥米线野生菌火锅'),
        ('兰州正宁路夜市', '兰州', '兰州最热闹的夜市，烤羊肉串鸡蛋醪糟牛肉面'),
        ('乌鲁木齐大巴扎', '乌鲁木齐', '世界规模最大的巴扎，新疆特产美食文化大观园'),
        ('南宁中山路', '南宁', '南宁老街美食天堂，老友粉柠檬鸭酸嘢'),
        ('贵阳青云路', '贵阳', '酸汤鱼肠旺面丝娃娃的贵州美食聚集地'),
        ('海口骑楼老街', '海口', '百年骑楼南洋风情，海南鸡饭清补凉老爸茶'),
        ('长春桂林路', '长春', '长春最繁华的商业美食街，东北烧烤韩式料理'),
        ('南昌绳金塔美食街', '南昌', '赣菜美食街，瓦罐汤拌粉藜蒿炒腊肉的江西味道'),
        ('福州三坊七巷', '福州', '明清建筑博物馆中的闽菜美食天堂佛跳墙鱼丸'),
    ],
    '户外探险': [
        ('四姑娘山', '阿坝', '蜀山皇后，户外登山徒步的圣地，东方阿尔卑斯'),
        ('梅里雪山', '迪庆', '藏区八大神山之首，日照金山的绝美雪山震撼'),
        ('贡嘎雪山', '甘孜', '蜀山之王，海拔7556米的极高山攀登挑战'),
        ('虎跳峡', '丽江', '世界上最深的峡谷之一，金沙江咆哮穿越玉龙雪山'),
        ('巴丹吉林沙漠', '阿拉善', '世界最高沙峰必鲁图峰，沙漠越野探险的终极体验'),
        ('墨脱', '林芝', '中国最后通公路的县城，徒步者的终极圣地'),
        ('独库公路', '阿克苏', '中国最美公路之一，一日观四季十里不同天'),
        ('川藏线318国道', '成都', '中国最美景观大道，从成都到拉萨的天路之旅'),
        ('雅鲁藏布江大峡谷', '林芝', '世界第一大峡谷，秘境深处的南迦巴瓦峰'),
        ('珠峰大本营', '日喀则', '世界之巅珠穆朗玛脚下，极致的高原挑战体验'),
        ('哈巴雪山', '迪庆', '入门级雪山攀登首选，海拔5396米的登山训练场'),
        ('冈仁波齐', '阿里', '神山之王，藏传佛教印度教耆那教共同认定的世界中心'),
        ('怒江大峡谷', '怒江', '世界第二大峡谷，傈僳族独龙族的秘境家园'),
        ('乌孙古道', '伊犁', '新疆最美徒步路线，穿越天山南北的千年古道'),
        ('四姑娘山大峰', '阿坝', '海拔5025米入门雪山攀登，户外运动爱好者进阶之地'),
        ('太行山挂壁公路', '晋城', '人工天河，悬崖上的公路奇迹，自驾越野的天堂'),
        ('长江三峡', '宜昌', '瞿塘峡巫峡西陵峡，徒步三峡古道感受壮美山河'),
        ('雨崩村', '迪庆', '不去天堂就去雨崩，世外桃源中的徒步圣地'),
        ('洛克线', '凉山', '世界级徒步路线，从木里穿越到稻城亚丁'),
        ('帕米尔高原', '喀什', '世界屋脊上的塔吉克风情，慕士塔格峰的冰雪世界'),
        ('漠河极光', '大兴安岭', '中国最北端，北极村极光冰雪体验'),
        ('库布齐沙漠', '鄂尔多斯', '离北京最近的沙漠，沙漠徒步越野露营'),
    ],
}

# 标签词库
TAGS = [
    '世界遗产', '5A景区', '4A景区', '国家级风景名胜区', '国家公园',
    '亲子游', '情侣游', '摄影圣地', '网红打卡', '户外运动',
    '温泉', '滑雪', '漂流', '赏花', '红叶',
    '日出', '日落', '星空', '云海', '雾凇',
    '古建筑', '博物馆', '寺庙', '民俗', '节庆',
    '美食', '购物', '夜市', '酒吧', '民宿',
    '适合老人', '无障碍设施', '停车场', '导游服务', '免费开放',
]

# 价格等级描述
PRICE_LEVELS = [1, 2, 3, 4, 5]


def set_seed(seed=42):
    np.random.seed(seed)


def generate_attractions():
    """生成800个景点"""
    attractions = []
    attr_id = 0

    for atype, attr_list in REAL_ATTRACTIONS.items():
        for name, city, desc in attr_list:
            attr_id += 1
            # 随机选择2-4个标签
            n_tags = np.random.randint(2, 5)
            tags = '|'.join(np.random.choice(TAGS, size=n_tags, replace=False))
            # 平均评分 3.0-5.0
            avg_rating = round(np.random.uniform(3.0, 5.0), 1)
            # 评论数
            num_reviews = int(np.random.choice([500, 1500, 3000, 6000, 10000, 15000],
                                                p=[0.1, 0.2, 0.3, 0.2, 0.15, 0.05]))
            price_level = int(np.random.choice(PRICE_LEVELS, p=[0.15, 0.25, 0.30, 0.20, 0.10]))

            attractions.append({
                'attraction_id': f'A{attr_id:04d}',
                'name': name,
                'type': atype,
                'city': city,
                'tags': tags,
                'description': desc,
                'avg_rating': avg_rating,
                'num_reviews': num_reviews,
                'price_level': price_level,
            })

    # 生成剩余景点以达到800（使用随机组合）
    while len(attractions) < NUM_ATTRACTIONS:
        attr_id += 1
        atype = np.random.choice(ATTRACTION_TYPES)
        city = np.random.choice(CITIES)
        n_tags = np.random.randint(2, 5)
        tags = '|'.join(np.random.choice(TAGS, size=n_tags, replace=False))
        avg_rating = round(np.random.uniform(3.0, 5.0), 1)
        num_reviews = int(np.random.choice([500, 1500, 3000, 6000, 10000], p=[0.15, 0.25, 0.3, 0.2, 0.1]))
        price_level = int(np.random.choice(PRICE_LEVELS, p=[0.15, 0.25, 0.30, 0.20, 0.10]))
        name = f'{city}{np.random.choice(["森林公园","文化街区","主题公园","购物中心","户外基地"])}'

        attractions.append({
            'attraction_id': f'A{attr_id:04d}',
            'name': name,
            'type': atype,
            'city': city,
            'tags': tags,
            'description': f'{name}是一处{atype}类型的优质景点，位于{city}，深受游客喜爱。',
            'avg_rating': avg_rating,
            'num_reviews': num_reviews,
            'price_level': price_level,
        })

    df = pd.DataFrame(attractions)
    print(f'生成景点: {len(df)} 条')
    return df


def generate_users():
    """生成2500个用户，每人有1-3个偏好类型"""
    users = []
    genders = ['男', '女']
    age_groups = [(18, 25, 0.30), (26, 35, 0.35), (36, 50, 0.25), (51, 65, 0.10)]

    # 城市权重（一线城市用户多）
    city_weights = np.ones(len(CITIES))
    # 北京上海广州深圳成都杭州权重更高
    for i, c in enumerate(CITIES):
        if c in ['北京', '上海', '广州', '深圳', '成都', '杭州']:
            city_weights[i] = 3.0
    city_weights /= city_weights.sum()

    for uid in range(1, NUM_USERS + 1):
        gender = np.random.choice(genders, p=[0.45, 0.55])
        # 根据年龄组抽样
        ag = np.random.choice(range(len(age_groups)), p=[g[2] for g in age_groups])
        age_lo, age_hi = age_groups[ag][0], age_groups[ag][1]
        age = np.random.randint(age_lo, age_hi + 1)
        city = np.random.choice(CITIES, p=city_weights)
        # 用户偏好1-3个景点类型
        n_pref = np.random.randint(1, 4)
        pref_types = '|'.join(np.random.choice(ATTRACTION_TYPES, size=n_pref, replace=False))

        reg_date = datetime(2020, 1, 1) + timedelta(days=np.random.randint(0, 1500))

        users.append({
            'user_id': f'U{uid:04d}',
            'age': age,
            'gender': gender,
            'city': city,
            'pref_types': pref_types,
            'reg_date': reg_date.strftime('%Y-%m-%d'),
        })

    df = pd.DataFrame(users)
    print(f'生成用户: {len(df)} 条')
    return df


def generate_ratings(users_df, attractions_df):
    """生成评分数据，模拟用户偏好行为，保证稀疏度约96%"""
    total_cells = len(users_df) * len(attractions_df)
    target_rated = int(total_cells * (1 - SPARSITY_TARGET))  # 约85000

    user_prefs = {}
    for _, u in users_df.iterrows():
        prefs = u['pref_types'].split('|')
        user_prefs[u['user_id']] = prefs

    attraction_types = {}
    for _, a in attractions_df.iterrows():
        attraction_types[a['attraction_id']] = a['type']

    # 生成评分：偏好类型匹配的景点有更高概率被评分且评分更高
    rng = np.random.default_rng(42)
    ratings = []
    rating_id = 0

    # 为了模拟真实行为：每个用户至少评分 10-60 个景点
    # 偏好类型匹配的景点评分概率更高，不匹配的低
    user_ids = users_df['user_id'].tolist()
    attr_ids = attractions_df['attraction_id'].tolist()
    user_indices = {uid: i for i, uid in enumerate(user_ids)}
    attr_indices = {aid: i for i, aid in enumerate(attr_ids)}

    for _, user in users_df.iterrows():
        uid = user['user_id']
        prefs = user_prefs[uid]
        n_ratings = rng.integers(10, 61)  # 每个用户评分10-60个
        rated_attrs = set()

        # 70%评分配给偏好类型匹配的景点，30%给不匹配的
        n_pref = int(n_ratings * 0.7)
        n_other = n_ratings - n_pref

        # 偏好匹配的景点
        pref_attrs = attractions_df[attractions_df['type'].isin(prefs)]['attraction_id'].tolist()
        other_attrs = attractions_df[~attractions_df['type'].isin(prefs)]['attraction_id'].tolist()

        chosen_pref = list(rng.choice(pref_attrs, size=min(n_pref, len(pref_attrs)), replace=False))
        chosen_other = list(rng.choice(other_attrs, size=min(n_other, len(other_attrs)), replace=False))

        for aid in chosen_pref + chosen_other:
            rated_attrs.add(aid)
            # 偏好匹配的评分偏向高分(3-5)，不匹配的偏向中低分(1-4)
            if aid in chosen_pref:
                score = rng.choice([3, 4, 4, 5, 5, 4, 3, 5, 4, 5])
            else:
                score = rng.choice([1, 2, 3, 3, 4, 2, 1, 3, 2, 3])
            # 添加噪声
            noise = rng.integers(-1, 2)
            score = max(1, min(5, score + noise))

            days_ago = rng.integers(1, 1000)
            rating_date = (datetime(2026, 6, 6) - timedelta(days=int(days_ago))).strftime('%Y-%m-%d')

            ratings.append({
                'user_id': uid,
                'attraction_id': aid,
                'rating': int(score),
                'rating_date': rating_date,
            })

    # 如果达不到目标数量，补充一些随机评分
    while len(ratings) < target_rated:
        uid = rng.choice(user_ids)
        aid = rng.choice(attr_ids)
        # 检查是否已存在
        rating_id += 1
        score = rng.choice([3, 4, 5, 4, 3, 2, 4, 5, 3, 1])
        days_ago = rng.integers(1, 1000)
        rating_date = (datetime(2026, 6, 6) - timedelta(days=int(days_ago))).strftime('%Y-%m-%d')
        ratings.append({
            'user_id': uid,
            'attraction_id': aid,
            'rating': int(score),
            'rating_date': rating_date,
        })

    # 去重（保留首次）
    df = pd.DataFrame(ratings)
    df = df.drop_duplicates(subset=['user_id', 'attraction_id'], keep='first')
    # 截断到目标数量
    df = df.head(NUM_RATINGS)

    actual_sparsity = 1 - len(df) / (len(users_df) * len(attractions_df))
    print(f'生成评分: {len(df)} 条，实际稀疏度: {actual_sparsity:.3f}')
    return df


def main():
    set_seed(42)

    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'raw')
    os.makedirs(output_dir, exist_ok=True)

    print('=' * 50)
    print('开始生成合成旅游数据集...')
    print('=' * 50)

    # 生成景点
    attractions_df = generate_attractions()
    # 生成用户
    users_df = generate_users()
    # 生成评分（依赖用户和景点）
    ratings_df = generate_ratings(users_df, attractions_df)

    # 保存
    users_df.to_csv(os.path.join(output_dir, 'users.csv'), index=False, encoding='utf-8-sig')
    attractions_df.to_csv(os.path.join(output_dir, 'attractions.csv'), index=False, encoding='utf-8-sig')
    ratings_df.to_csv(os.path.join(output_dir, 'ratings.csv'), index=False, encoding='utf-8-sig')

    print('=' * 50)
    print('数据集生成完成！')
    print(f'  用户表: {len(users_df)} 条 → data/raw/users.csv')
    print(f'  景点表: {len(attractions_df)} 条 → data/raw/attractions.csv')
    print(f'  评分表: {len(ratings_df)} 条 → data/raw/ratings.csv')
    # 统计信息
    sparsity = 1 - len(ratings_df) / (len(users_df) * len(attractions_df))
    print(f'\n统计信息:')
    print(f'  评分矩阵稀疏度: {sparsity:.3f}')
    print(f'  景点类型分布:')
    for t in ATTRACTION_TYPES:
        count = len(attractions_df[attractions_df['type'] == t])
        print(f'    {t}: {count}')
    print(f'  用户性别分布: 男={len(users_df[users_df["gender"]=="男"])}, 女={len(users_df[users_df["gender"]=="女"])}')
    print(f'  评分分布:')
    for r in range(1, 6):
        count = len(ratings_df[ratings_df['rating'] == r])
        print(f'    {r}分: {count}')


if __name__ == '__main__':
    main()
