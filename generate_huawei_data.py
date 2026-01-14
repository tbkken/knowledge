import pandas as pd
import random
from datetime import datetime, timedelta
import json

# 设置随机种子以便复现
random.seed(42)

# ========== 1. 商品表数据 ==========
def generate_products(n=1000):
    """生成商品表数据"""

    # 华为产品分类和具体型号
    products_data = {
        '手机': [
            'Mate 60 Pro', 'Mate 60', 'Mate 60 Pro+', 'Mate X5',
            'P60 Pro', 'P60', 'P60 Art', 'nova 12 Pro',
            'nova 12', 'nova 11 Pro', 'nova 11', 'nova Y91',
            'Mate 50 Pro', 'Mate 50', 'P50 Pro', 'P50'
        ],
        '平板': [
            'MatePad Pro 13.2英寸', 'MatePad Pro 11英寸',
            'MatePad 11.5英寸', 'MatePad SE 10.4英寸',
            'MatePad Air', 'MatePad 10.4英寸'
        ],
        '手表': [
            'WATCH Ultimate', 'WATCH GT 4', 'WATCH GT 3',
            'WATCH FIT 3', 'WATCH FIT 2', 'WATCH D2',
            'WATCH 4 Pro', 'WATCH Buds', 'WATCH GT Runner'
        ],
        '耳机': [
            'FreeBuds Pro 3', 'FreeBuds 5', 'FreeBuds 4',
            'FreeBuds SE 2', 'FreeLace Pro 2', 'FreeLace',
            'FreeClip', 'FreeBuds Lipstick'
        ],
        '笔记本': [
            'MateBook X Pro', 'MateBook 14', 'MateBook 16',
            'MateBook D 14', 'MateBook D 16', 'MateBook E'
        ],
        '路由器': [
            'WiFi 7 路由器BE7 Pro', 'WiFi 6+ 路由器AX6',
            'WiFi 6 路由器AX3 Pro', '5G CPE Pro 2',
            '4G路由2 Pro', '子母路由Q6'
        ],
        '智慧屏': [
            'Vision Smart Screen V5 Pro 98英寸', 'Vision 85英寸',
            'Vision 75英寸', 'Vision 65英寸', 'Vision 55英寸',
            'Vision SE 75英寸', 'Vision SE 65英寸'
        ],
        '配件': [
            '66W超级快充充电器', '100W超级快充车充',
            '无线充电器', '40W无线充电器', '手机壳',
            '钢化膜', '数据线', 'Type-C转换器',
            '蓝牙键盘', '蓝牙鼠标', '移动硬盘', 'U盘'
        ]
    }

    # 价格范围
    price_ranges = {
        '手机': (1999, 12999),
        '平板': (1499, 7999),
        '手表': (799, 5999),
        '耳机': (299, 1999),
        '笔记本': (4999, 14999),
        '路由器': (199, 2999),
        '智慧屏': (2999, 29999),
        '配件': (19, 999)
    }

    products = []
    product_id = 1

    # 为每个分类生成产品
    for category, models in products_data.items():
        # 根据分类确定生成数量
        if category in ['手机', '配件']:
            count = int(n * 0.25)  # 25%
        elif category in ['手表', '耳机']:
            count = int(n * 0.15)  # 15%
        else:
            count = int(n * 0.1)   # 10%

        for _ in range(count):
            model = random.choice(models)

            # 生成配置选项
            if category == '手机':
                storage = random.choice(['128GB', '256GB', '512GB', '1TB'])
                color = random.choice(['曜金黑', '雅丹黑', '白沙银', '雅川青', '南糯紫'])
                product_name = f'华为 {model} {storage} {color}'
            elif category == '平板':
                storage = random.choice(['128GB', '256GB', '512GB'])
                color = random.choice(['曜石灰', '羽砂白', '羽砂紫'])
                product_name = f'华为 {model} {storage} {color}'
            elif category == '手表':
                color = random.choice(['黑色', '银色', '金色', '白色'])
                band = random.choice(['氟橡胶表带', '真皮表带', '钛金属表带', '尼龙表带'])
                product_name = f'华为 {model} {color} {band}'
            elif category == '笔记本':
                cpu = random.choice(['Intel i5', 'Intel i7', 'Intel i9'])
                ram = random.choice(['16GB', '32GB'])
                product_name = f'华为 {model} {cpu} {ram}'
            else:
                product_name = f'华为 {model}'

            # 价格
            min_price, max_price = price_ranges[category]
            base_price = random.randint(min_price, max_price)
            # 价格尾数处理（99结尾）
            price = (base_price // 100) * 100 + 99

            # 库存和销量
            stock = random.randint(10, 5000)
            sales_count = random.randint(100, 50000)

            # 评分（4.0-5.0）
            rating = round(random.uniform(4.0, 5.0), 1)

            # 时间
            days_ago = random.randint(1, 730)  # 最近2年
            created_at = datetime.now() - timedelta(days=days_ago)
            updated_at = created_at + timedelta(days=random.randint(0, days_ago))

            products.append({
                'product_id': product_id,
                'product_name': product_name,
                'category': category,
                'brand': '华为',
                'price': price,
                'stock': stock,
                'sales_count': sales_count,
                'rating': rating,
                'created_at': created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': updated_at.strftime('%Y-%m-%d %H:%M:%S')
            })

            product_id += 1

    return pd.DataFrame(products)


# ========== 2. 用户评论表数据 ==========
def generate_reviews(products_df, n=1000):
    """生成用户评论表数据"""

    # 用户名前缀
    name_prefixes = ['用户', '花粉', '科技', '数码', '手机', '极客']

    # 评论模板（根据评分）
    positive_comments = [
        '非常满意，华为品质值得信赖！',
        '用了几天，体验很好，速度很快！',
        '外观精美，手感一流，性能强劲！',
        '拍照效果超级棒，夜景模式很惊艳！',
        '电池续航能力强，一天重度使用完全够用！',
        '鸿蒙系统流畅度非常高，体验极佳！',
        '做工精细，质感超好，不愧是华为！',
        '信号稳定，通话清晰，5G速度超快！',
        '屏幕显示效果细腻，色彩还原准确！',
        '快充速度惊人，半小时就能充满！',
        '物流很快，包装完整，客服态度好！',
        '性价比很高，功能强大，值得购买！',
        '家人都在用华为，品质有保障！',
        '音质清晰，降噪效果明显！',
        '设计简约大气，商务范十足！'
    ]

    medium_comments = [
        '整体不错，但价格稍微有点贵',
        '使用感受良好，就是发热有点明显',
        '功能齐全，但需要时间适应',
        '外观设计不错，配置也够用',
        '总体满意，性价比还可以',
        '产品质量可以，符合预期',
        '用着还行，暂时没发现什么问题',
        '拍照效果还可以，但和宣传有点差距'
    ]

    negative_comments = [
        '价格偏高，性价比一般',
        '发热比较严重，玩游戏会烫手',
        '电池续航不太理想，需要经常充电',
        '系统偶尔会卡顿，希望优化',
        '外观设计比较普通，没有惊喜',
        '拍照效果一般，和竞品有差距'
    ]

    reviews = []
    product_ids = products_df['product_id'].tolist()

    for i in range(n):
        product_id = random.choice(product_ids)
        user_id = random.randint(10001, 99999)
        user_name = f'{random.choice(name_prefixes)}{random.randint(1000, 9999)}'

        # 评分（1-5星）
        rating = random.choices([5, 4, 3, 2, 1], weights=[60, 25, 10, 3, 2])[0]

        # 根据评分选择评论内容
        if rating >= 4:
            content = random.choice(positive_comments)
        elif rating == 3:
            content = random.choice(medium_comments)
        else:
            content = random.choice(negative_comments)

        # 有些评论会追加更多细节
        if random.random() < 0.3:
            extra_details = [
                '发货速度很快，包装严实。',
                '送了一些小礼品，很贴心。',
                '比实体店便宜不少，划算。',
                '推荐给朋友了，他们也想买。',
                '已经是第二次购买华为产品了。',
                '客服解答很耐心，点赞。',
                '物流很给力，隔天就到了。'
            ]
            content += random.choice(extra_details)

        # 评论图片（30%的概率有图片）
        if random.random() < 0.3:
            img_count = random.randint(1, 4)
            images = ','.join([f'img_{random.randint(1000, 9999)}.jpg' for _ in range(img_count)])
        else:
            images = ''

        # 有用数
        helpful_count = random.randint(0, 500)

        # 创建时间
        days_ago = random.randint(1, 365)
        created_at = datetime.now() - timedelta(days=days_ago, hours=random.randint(0, 23))

        reviews.append({
            'review_id': i + 1,
            'product_id': product_id,
            'user_id': user_id,
            'user_name': user_name,
            'rating': rating,
            'content': content,
            'images': images,
            'helpful_count': helpful_count,
            'created_at': created_at.strftime('%Y-%m-%d %H:%M:%S')
        })

    return pd.DataFrame(reviews)


# ========== 3. QA问答表数据 ==========
def generate_qa(products_df, n=1000):
    """生成QA问答表数据"""

    # 问题模板
    questions = [
        '这款产品支持5G吗？',
        '电池容量是多少？',
        '支持无线充电吗？',
        '有什么颜色可以选择？',
        '保修期是多久？',
        '发货地是哪里？多久能到？',
        '支持分期付款吗？',
        '能用花呗吗？',
        '有现货吗？什么时候发货？',
        '和上一代相比有什么升级？',
        '屏幕是什么材质的？',
        '支持NFC吗？',
        '防水等级是多少？',
        '充电器是多少W的？',
        '运行内存是多大？',
        '相机像素是多少？',
        '支持内存卡扩展吗？',
        '是双卡双待吗？',
        '重量大概多少？',
        '屏幕刷新率是多少？',
        '这个价格还会降吗？',
        '有学生优惠吗？',
        '可以以旧换新吗？',
        '送耳机吗？',
        '包装里有什么配件？'
    ]

    # 回答模板
    answers_template = {
        '支持5G': ['支持5G网络，体验更快的网速！', '是的，支持5G全网通。', '支持5G，建议搭配5G套餐使用。'],
        '电池': ['电池容量{cap}mAh，续航能力强。', '配备{cap}mAh大电池，一天重度使用没问题。'],
        '无线充电': ['支持无线充电，最高{w}W。', '不支持无线充电，但支持{w}W有线快充。'],
        '颜色': ['有{colors}等多种颜色可选。', '目前在售颜色有：{colors}'],
        '保修': ['全国联保一年，重要部件两年保修。', '享受华为官方一年质保服务。'],
        '发货': ['从{city}发货，一般2-3天到货。', '正常48小时内发货，具体以物流信息为准。'],
        '分期': ['支持花呗、信用卡分期付款。', '可以使用花呗、京东白条等分期。'],
        '现货': ['有现货，下单后24小时内发货。', '现货供应，当日下单次日达。'],
        '升级': ['升级了处理器、相机和电池，性能提升明显。', '主要在芯片、屏幕、拍照方面有较大提升。'],
        '屏幕': ['采用OLED屏幕，显示效果出色。', '使用{size}英寸AMOLED屏幕。'],
        'NFC': ['支持NFC功能，可以刷公交卡。', '支持NFC，可以用来支付和开门禁。'],
        '防水': ['防水等级IP68，日常防水没问题。', '支持IP68级防尘防水。'],
        '充电器': ['标配{w}W快充充电器。', '支持最高{w}W超级快充。'],
        '内存': ['运行内存{ram}，存储{storage}。', '配备{ram}运行内存。'],
        '相机': ['后置{mp}万像素主摄，拍照清晰。', '采用{mp}万像素摄像头。'],
        '扩展': ['不支持内存卡扩展。', '支持NM存储卡扩展。'],
        '双卡': ['支持双卡双待双5G。', '是的，支持双卡。'],
        '重量': ['整机重量约{weight}g，手感不错。', '净重{weight}克左右。'],
        '刷新率': ['屏幕支持{rate}Hz高刷新率。', '最高{rate}Hz自适应刷新率。'],
        '降价': ['价格以页面显示为准，建议关注官方活动。', '价格稳定，可以放心购买。'],
        '学生优惠': ['有学生专享优惠，凭学生证可享折扣。', '可以关注华为学生优惠活动。'],
        '以旧换新': ['支持以旧换新，具体估价看旧机型号。', '参与以旧换新最高可抵{amount}元。'],
        '配件': ['包装含充电器、数据线、卡针、保护壳。', '标配充电器、Type-C数据线、说明书。']
    }

    qa_list = []
    product_ids = products_df['product_id'].tolist()

    for i in range(n):
        product_id = random.choice(product_ids)

        # 提问用户
        q_user_id = random.randint(10001, 99999)
        q_user_name = f'用户{random.randint(1000, 9999)}'

        # 问题
        question = random.choice(questions)

        # 回答用户（70%是客服，30%是其他用户）
        if random.random() < 0.7:
            a_user_id = 1  # 客服ID
            a_user_name = '华为官方客服'
        else:
            a_user_id = random.randint(10001, 99999)
            a_user_name = f'热心用户{random.randint(1000, 9999)}'

        # 生成回答
        answer_key = random.choice(list(answers_template.keys()))
        answer_templates = answers_template[answer_key]
        answer = random.choice(answer_templates)

        # 填充回答中的变量
        answer = answer.format(
            cap=random.choice([4500, 5000, 5500, 6000]),
            w=random.choice([40, 66, 88, 100]),
            colors='曜金黑、白沙银、雅川青',
            city=random.choice(['深圳', '东莞', '上海', '北京']),
            size=random.choice([6.1, 6.5, 6.7, 6.8]),
            ram=random.choice(['8GB', '12GB', '16GB']),
            storage=random.choice(['256GB', '512GB', '1TB']),
            mp=random.choice([50, 64, 108, 200]),
            weight=random.randint(180, 240),
            rate=random.choice([90, 120, 144]),
            amount=random.choice([500, 800, 1000, 1500])
        )

        # 有用数
        helpful_count = random.randint(0, 200)

        # 时间
        q_days_ago = random.randint(1, 365)
        question_time = datetime.now() - timedelta(days=q_days_ago, hours=random.randint(0, 23))

        # 回答时间在提问后几小时到几天
        answer_delay = timedelta(hours=random.randint(1, 72))
        answer_time = question_time + answer_delay

        qa_list.append({
            'qa_id': i + 1,
            'product_id': product_id,
            'question_user_id': q_user_id,
            'question_user_name': q_user_name,
            'question': question,
            'question_time': question_time.strftime('%Y-%m-%d %H:%M:%S'),
            'answer_user_id': a_user_id,
            'answer_user_name': a_user_name,
            'answer': answer,
            'answer_time': answer_time.strftime('%Y-%m-%d %H:%M:%S'),
            'helpful_count': helpful_count
        })

    return pd.DataFrame(qa_list)


# ========== 4. 商品详情表数据 ==========
def generate_product_details(products_df):
    """生成商品详情表数据"""

    details = []

    for idx, product in products_df.iterrows():
        product_id = product['product_id']
        category = product['category']
        product_name = product['product_name']

        # 描述
        descriptions = {
            '手机': f'{product_name}，搭载强大处理器，配备高清摄像头，支持5G网络，鸿蒙操作系统，带来流畅体验。',
            '平板': f'{product_name}，大屏视觉享受，强劲性能，适合办公娱乐，支持手写笔，多屏协同功能。',
            '手表': f'{product_name}，健康监测，运动追踪，长续航，支持独立通话，时尚设计。',
            '耳机': f'{product_name}，主动降噪，高保真音质，舒适佩戴，长续航，支持快充。',
            '笔记本': f'{product_name}，轻薄便携，高性能处理器，高色域屏幕，全天续航，多屏协同。',
            '路由器': f'{product_name}，高速稳定，信号覆盖广，智能组网，支持多设备连接。',
            '智慧屏': f'{product_name}，超高清画质，智慧交互，音画俱佳，海量内容，智能家居中心。',
            '配件': f'{product_name}，华为原装配件，品质保证，完美适配华为设备。'
        }

        description = descriptions.get(category, f'{product_name}，华为精品，品质保证。')

        # 规格参数（根据分类生成）
        specs = {}

        if category == '手机':
            specs = {
                '屏幕尺寸': random.choice(['6.1英寸', '6.5英寸', '6.7英寸', '6.8英寸']),
                '分辨率': random.choice(['2400×1080', '2772×1224', '2880×1312']),
                '处理器': random.choice(['骁龙8 Gen 2', '麒麟9000S', '骁龙8+ Gen 1']),
                '运行内存': random.choice(['8GB', '12GB', '16GB']),
                '存储容量': random.choice(['256GB', '512GB', '1TB']),
                '后置摄像头': random.choice(['50MP+12MP+12MP', '50MP+48MP+12MP']),
                '前置摄像头': random.choice(['13MP', '32MP', '60MP']),
                '电池容量': f'{random.choice([4500, 5000, 5500])}mAh',
                '充电功率': random.choice(['66W', '88W', '100W']),
                '操作系统': 'HarmonyOS 4.0',
                '网络制式': '5G全网通',
                '重量': f'{random.randint(190, 230)}g'
            }
        elif category == '平板':
            specs = {
                '屏幕尺寸': random.choice(['10.4英寸', '11英寸', '11.5英寸', '13.2英寸']),
                '分辨率': random.choice(['2000×1200', '2560×1600', '2880×1920']),
                '处理器': random.choice(['骁龙870', '麒麟9000S', '骁龙8+ Gen 1']),
                '运行内存': random.choice(['8GB', '12GB', '16GB']),
                '存储容量': random.choice(['128GB', '256GB', '512GB']),
                '电池容量': f'{random.choice([7250, 8300, 10050])}mAh',
                '操作系统': 'HarmonyOS 4.0',
                '重量': f'{random.randint(460, 580)}g'
            }
        elif category == '手表':
            specs = {
                '表盘尺寸': random.choice(['42mm', '46mm', '48mm']),
                '屏幕类型': 'AMOLED',
                '防水等级': random.choice(['IP68', '5ATM', '10ATM']),
                '电池续航': random.choice(['7天', '14天', '21天']),
                '传感器': '心率、血氧、加速度、陀螺仪、气压、GPS',
                '连接方式': '蓝牙5.2',
                '重量': f'{random.randint(35, 65)}g'
            }
        elif category == '耳机':
            specs = {
                '类型': random.choice(['入耳式', '半入耳式', '颈挂式']),
                '降噪': random.choice(['主动降噪', '被动降噪', '无降噪']),
                '续航时间': random.choice(['4小时', '5小时', '6小时', '8小时']),
                '充电盒续航': random.choice(['20小时', '30小时', '40小时']),
                '蓝牙版本': '5.2',
                '防水等级': random.choice(['IP54', 'IPX4', 'IP55']),
                '重量': f'{random.randint(4, 6)}g/只'
            }
        elif category == '笔记本':
            specs = {
                '屏幕尺寸': random.choice(['13.9英寸', '14英寸', '15.6英寸', '16英寸']),
                '分辨率': random.choice(['2520×1680', '2880×1920', '3072×2048']),
                '处理器': random.choice(['Intel i5-13500H', 'Intel i7-13700H', 'Intel i9-13900H']),
                '运行内存': random.choice(['16GB', '32GB']),
                '存储容量': random.choice(['512GB SSD', '1TB SSD']),
                '显卡': random.choice(['集成显卡', 'NVIDIA MX550', 'Intel Iris Xe']),
                '电池容量': f'{random.choice([56, 60, 84])}Wh',
                '重量': f'{random.uniform(1.3, 1.8):.1f}kg'
            }
        elif category == '路由器':
            specs = {
                '无线标准': random.choice(['WiFi 6', 'WiFi 6+', 'WiFi 7']),
                '传输速率': random.choice(['3000Mbps', '5400Mbps', '6600Mbps']),
                '网络接口': random.choice(['4个千兆网口', '1个2.5G网口+3个千兆网口']),
                '天线数量': random.choice(['4根', '6根', '8根']),
                '处理器': '四核1.4GHz',
                '内存': random.choice(['256MB', '512MB']),
                '覆盖面积': random.choice(['120㎡', '150㎡', '200㎡'])
            }
        elif category == '智慧屏':
            specs = {
                '屏幕尺寸': random.choice(['55英寸', '65英寸', '75英寸', '85英寸', '98英寸']),
                '分辨率': random.choice(['3840×2160（4K）', '7680×4320（8K）']),
                '屏幕类型': random.choice(['LED', 'QLED', 'OLED']),
                '刷新率': random.choice(['60Hz', '120Hz']),
                '音响系统': random.choice(['2×10W', '2×15W+1×20W', '4×12W']),
                '操作系统': 'HarmonyOS',
                'HDR': 'HDR10+',
                '接口': 'HDMI×3、USB×2'
            }
        else:  # 配件
            specs = {
                '品牌': '华为',
                '类型': category,
                '适配设备': '华为全系列设备'
            }

        # 商品图片
        img_count = random.randint(5, 10)
        images = ','.join([f'product_{product_id}_{i}.jpg' for i in range(1, img_count + 1)])

        # 视频链接
        video_url = f'https://video.huawei.com/product_{product_id}.mp4' if random.random() < 0.6 else ''

        # 保修信息
        warranty = '全国联保一年，主要部件保修两年。7天无理由退换货，15天换货，一年保修。'

        details.append({
            'detail_id': idx + 1,
            'product_id': product_id,
            'description': description,
            'specifications': json.dumps(specs, ensure_ascii=False),
            'images': images,
            'video_url': video_url,
            'warranty': warranty
        })

    return pd.DataFrame(details)


# ========== 主函数 ==========
def main():
    print("开始生成华为商城测试数据...")

    # 1. 生成商品表
    print("正在生成商品表...")
    products_df = generate_products(1000)
    print(f"商品表生成完成，共 {len(products_df)} 条数据")

    # 2. 生成评论表
    print("正在生成评论表...")
    reviews_df = generate_reviews(products_df, 1000)
    print(f"评论表生成完成，共 {len(reviews_df)} 条数据")

    # 3. 生成QA问答表
    print("正在生成QA问答表...")
    qa_df = generate_qa(products_df, 1000)
    print(f"QA问答表生成完成，共 {len(qa_df)} 条数据")

    # 4. 生成商品详情表
    print("正在生成商品详情表...")
    details_df = generate_product_details(products_df)
    print(f"商品详情表生成完成，共 {len(details_df)} 条数据")

    # 5. 保存到Excel
    print("\n正在保存到Excel文件...")
    with pd.ExcelWriter('data.xlsx', engine='openpyxl') as writer:
        products_df.to_excel(writer, sheet_name='商品表', index=False)
        reviews_df.to_excel(writer, sheet_name='用户评论表', index=False)
        qa_df.to_excel(writer, sheet_name='QA问答表', index=False)
        details_df.to_excel(writer, sheet_name='商品详情表', index=False)

    print("√ 所有数据已成功保存到 data.xlsx")
    print("\n数据统计：")
    print(f"  - 商品表: {len(products_df)} 条")
    print(f"  - 评论表: {len(reviews_df)} 条")
    print(f"  - QA问答表: {len(qa_df)} 条")
    print(f"  - 商品详情表: {len(details_df)} 条")
    print(f"  总计: {len(products_df) + len(reviews_df) + len(qa_df) + len(details_df)} 条数据")


if __name__ == '__main__':
    main()
