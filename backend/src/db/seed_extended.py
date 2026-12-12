from sqlalchemy.orm import Session
from src.models.extended import (
    GameLevel,
    Achievement,
    CommunityTopic,
    CommunityPost,
    PostComment,
    WisdomCourse,
    JobPosting,
)


GAME_LEVELS_SEED = [
    {
        "name": "关卡 01", "title": "初级：校招面试", "difficulty": "easy", "difficulty_label": "简单",
        "description": "模拟校招面试场景，面试官会问一些基础的技术问题和行为问题，适合刚毕业的学生或实习生",
        "interviewer_role": "初级面试官", "company_type": "互联网公司", "interview_type": "校招",
        "question_count": 5, "time_limit_minutes": 30, "reward": "校招面试认证",
        "skills": ["基础知识", "自我介绍", "项目经验", "行为问题"],
        "objectives": ["完成 5 道基础面试问题", "掌握基础面试结构化表达", "获得校招面试认证"],
        "unlock_after_level_id": None, "icon": "🎓", "background": "bg-blue-50", "sort_order": 1,
    },
    {
        "name": "关卡 02", "title": "中级：社招面试", "difficulty": "medium", "difficulty_label": "中等",
        "description": "模拟社招面试场景，面试官会问一些项目经验和技术深度的问题，适合有1-3年工作经验的开发者",
        "interviewer_role": "中级面试官", "company_type": "科技公司", "interview_type": "社招",
        "question_count": 5, "time_limit_minutes": 45, "reward": "社招面试认证",
        "skills": ["项目经验", "技术深度", "问题解决", "团队协作"],
        "objectives": ["完成 5 道进阶技术与行为题", "展示真实项目深度", "获得社招面试认证"],
        "unlock_after_level_id": 1, "icon": "💼", "background": "bg-green-50", "sort_order": 2,
    },
    {
        "name": "关卡 03", "title": "高级：资深工程师面试", "difficulty": "hard", "difficulty_label": "困难",
        "description": "模拟资深工程师面试场景，面试官会问一些复杂的技术问题和系统设计问题，适合有3-5年工作经验的开发者",
        "interviewer_role": "高级面试官", "company_type": "大型科技公司", "interview_type": "社招",
        "question_count": 5, "time_limit_minutes": 60, "reward": "资深工程师面试认证",
        "skills": ["系统设计", "技术架构", "性能优化", "技术选型"],
        "objectives": ["完成 5 道高难度架构与原理题", "展示系统设计权衡能力", "获得资深工程师面试认证"],
        "unlock_after_level_id": 2, "icon": "🏆", "background": "bg-purple-50", "sort_order": 3,
    },
    {
        "name": "关卡 04", "title": "专家：技术总监面试", "difficulty": "hard", "difficulty_label": "专家",
        "description": "模拟技术总监面试场景，面试官会问一些战略和管理相关的问题，适合有5-8年工作经验的技术领导者",
        "interviewer_role": "技术总监", "company_type": "知名企业", "interview_type": "高管",
        "question_count": 5, "time_limit_minutes": 90, "reward": "技术总监面试认证",
        "skills": ["团队管理", "技术战略", "项目规划", "沟通协调"],
        "objectives": ["完成技术管理与高压决策考察", "展现团队影响与架构演进能力", "获得技术总监面试认证"],
        "unlock_after_level_id": 3, "icon": "📈", "background": "bg-orange-50", "sort_order": 4,
    },
    {
        "name": "关卡 05", "title": "大师：CTO 面试", "difficulty": "hard", "difficulty_label": "大师",
        "description": "模拟 CTO 面试场景，面试官会问一些公司战略和技术愿景的问题，适合有8年以上工作经验的高级技术领导者",
        "interviewer_role": "CTO", "company_type": "行业巨头", "interview_type": "高管",
        "question_count": 5, "time_limit_minutes": 120, "reward": "CTO 面试认证",
        "skills": ["公司战略", "技术愿景", "人才培养", "业务理解"],
        "objectives": ["攻克战略与组织级技术命题", "量化业务与研发效能收益", "获得 CTO 面试认证"],
        "unlock_after_level_id": 4, "icon": "👑", "background": "bg-red-50", "sort_order": 5,
    },
    {
        "name": "关卡 06", "title": "挑战：跨领域面试", "difficulty": "medium", "difficulty_label": "困难",
        "description": "模拟跨领域面试场景，面试官会问一些跨领域的技术问题，适合希望转型或扩展技能的开发者",
        "interviewer_role": "多领域专家", "company_type": "创新企业", "interview_type": "跨领域",
        "question_count": 5, "time_limit_minutes": 75, "reward": "跨领域专家认证",
        "skills": ["跨领域知识", "快速学习", "适应性", "创新思维"],
        "objectives": ["跨技术/产品/AI 多维作答", "展现复合型问题解决能力", "获得跨领域专家认证"],
        "unlock_after_level_id": 3, "icon": "🔄", "background": "bg-teal-50", "sort_order": 6,
    },
    {
        "name": "关卡 07", "title": "终极：FAANG 面试", "difficulty": "hard", "difficulty_label": "专家",
        "description": "模拟 FAANG 公司的面试场景，面试官会问一些极具挑战性的技术问题和系统设计问题",
        "interviewer_role": "FAANG 面试官", "company_type": "FAANG 公司", "interview_type": "高级",
        "question_count": 5, "time_limit_minutes": 90, "reward": "FAANG 面试认证",
        "skills": ["算法优化", "系统设计", "编码能力", "问题分析"],
        "objectives": ["高压高难全真挑战", "系统架构与原理全满分表现", "获得 FAANG 面试认证"],
        "unlock_after_level_id": 5, "icon": "🚀", "background": "bg-indigo-50", "sort_order": 7,
    },
]

ACHIEVEMENTS_SEED = [
    {"code": "first_try", "name": "初次尝试", "description": "完成第一次游戏式面试挑战", "icon": "Sparkles", "target_type": "level_complete", "target_value": 1, "points": 100},
    {"code": "high_accuracy", "name": "高分达人", "description": "单次关卡挑战综合得分达到 85 分以上", "icon": "CheckCircle", "target_type": "best_score", "target_value": 85, "points": 200},
    {"code": "three_levels", "name": "闯关先锋", "description": "累计通关 3 个不同面试关卡", "icon": "Trophy", "target_type": "level_complete", "target_value": 3, "points": 300},
    {"code": "interview_veteran", "name": "实战老兵", "description": "累计完成 2 次以上模拟面试或关卡挑战", "icon": "Calendar", "target_type": "total_attempts", "target_value": 2, "points": 150},
    {"code": "all_master", "name": "面霸大师", "description": "累计通关全部 7 个游戏化面试关卡", "icon": "BookOpen", "target_type": "level_complete", "target_value": 7, "points": 500},
]

COMMUNITY_TOPICS_SEED = [
    {"title": "如何准备大厂面试", "description": "分享大厂技术面、HR 面与项目复盘全流程备考经验", "post_count": 128, "participant_count": 356},
    {"title": "前端框架对比", "description": "Vue3 与 React 响应式、工程化、性能优化实战讨论", "post_count": 96, "participant_count": 289},
    {"title": "系统设计面试指南", "description": "高并发、分布式缓存、微服务与数据库架构题解析", "post_count": 84, "participant_count": 245},
    {"title": "简历优化技巧", "description": "如何用量化数据打磨项目亮点，提高简历筛选通过率", "post_count": 72, "participant_count": 210},
]

COMMUNITY_POSTS_SEED = [
    {
        "author_name": "匿名同学", "author_avatar": "👨‍💻", "post_type": "前端面试", "is_anonymous": True,
        "content": "刚刚结束了某大厂的二面，AI 点评说我的逻辑非常清晰，分享给大家我的面试经验和准备方法。首先，面试前把项目核心架构和性能指标量化梳理了一遍；其次，遇到不会的底层原理先讲思路再做合理推导；最后反问环节主动聊了团队工程化实践。",
        "likes": 128,
        "comments": [
            {"author_name": "面试新手", "content": "谢谢分享，项目指标量化这点太实用了！"},
            {"author_name": "技术爱好者", "content": "请问二面重点问了哪些 Vue3 原理题呀？"},
        ],
    },
    {
        "author_name": "面霸", "author_avatar": "💻", "post_type": "后端复盘", "is_anonymous": False,
        "content": "关于 Java 线程池和高并发缓存架构的深度复盘已整理完成。面试官特别关注核心线程数配置、拒绝策略以及 Redis 缓存击穿的互斥锁/逻辑过期对比，结合生产事故案例回答非常加分。",
        "likes": 256,
        "comments": [
            {"author_name": "Java 开发者", "content": "线程池参数和缓存一致性真是必考题，收藏学习了！"},
        ],
    },
    {
        "author_name": "求职小白", "author_avatar": "👩‍💼", "post_type": "产品经理", "is_anonymous": False,
        "content": "第一次模拟产品经理面试紧张到卡壳，通过 AI 报告里的 STAR 表达建议练了三轮，现在能清晰按用户痛点→方案权衡→北极星指标展开，流畅度提升非常明显！",
        "likes": 96,
        "comments": [],
    },
    {
        "author_name": "技术大牛", "author_avatar": "🧠", "post_type": "算法面试", "is_anonymous": False,
        "content": "分享一道字节跳动高频数组题复盘：从暴力 O(n^2) 到哈希表 O(n) 再到双指针 O(1) 空间优化，面试时先讲清边界条件与复杂度权衡，比直接背代码更受面试官认可。",
        "likes": 320,
        "comments": [],
    },
    {
        "author_name": "HR 视角", "author_avatar": "👥", "post_type": "面试技巧", "is_anonymous": False,
        "content": "作为面试官，最看重候选人的三个信号：1. 对自己简历上写的每一项技术都能讲清取舍；2. 面对追问情绪稳定、逻辑自洽；3. 有清晰的复盘与自驱成长意识。",
        "likes": 180,
        "comments": [],
    },
]

WISDOM_COURSES_SEED = [
    {"title": "逻辑思维提升", "category": "逻辑思维", "level": "初级", "duration": "6小时", "rating": 4.9, "students": 1200, "description": "通过系统训练提升逻辑思维能力，掌握金字塔原理与结构化思考方法。", "modules": ["逻辑基础", "结构化思考", "问题分析", "案例练习"]},
    {"title": "表达结构优化", "category": "表达结构", "level": "中级", "duration": "8小时", "rating": 4.8, "students": 980, "description": "深入掌握 STAR 法则与结论先行表达框架，大幅提升面试沟通说服力。", "modules": ["STAR法则", "表达框架", "语言组织", "实战模拟"]},
    {"title": "专业深度强化", "category": "专业深度", "level": "高级", "duration": "10小时", "rating": 4.7, "students": 750, "description": "拆解前后端与系统设计高频追问，打造专家级技术深度表达。", "modules": ["核心概念", "前沿技术", "问题解法", "深度思考"]},
    {"title": "面试技巧全攻略", "category": "面试技巧", "level": "初级", "duration": "5小时", "rating": 4.9, "students": 1500, "description": "全面覆盖简历优化、自我介绍、行为面试与薪资谈判全流程策略。", "modules": ["简历优化", "自我介绍", "行为问题", "薪资谈判"]},
]

JOB_POSTINGS_SEED = [
    {
        "title": "高级前端开发工程师", "company": "字节跳动", "salary": "25K-35K", "location": "北京",
        "experience": "3-5年", "education": "本科及以上", "job_type": "全职", "logo": "/logos/bytedance.svg",
        "tags": ["Vue3", "React", "TypeScript", "Node.js", "微前端", "性能优化"],
        "description": "负责公司核心产品的前端开发，参与产品需求分析和技术方案设计，与后端团队协作完成功能开发，优化用户体验和页面性能。",
        "responsibilities": ["负责公司核心产品的前端开发和维护", "参与产品需求分析和技术方案设计", "优化用户体验和页面性能", "制定前端技术规范和最佳实践"],
        "requirements": ["本科及以上学历，计算机相关专业", "3-5年前端开发经验", "精通Vue3、React、TypeScript等前端技术", "有微前端开发经验优先"],
        "benefits": ["五险一金", "年终奖", "带薪年假", "期权激励", "免费三餐", "健身房"],
        "company_info": "字节跳动是全球领先的内容平台公司，旗下拥有抖音、今日头条等知名产品。",
        "base_match_rate": 92, "publish_date": "2026-11-01", "deadline": "2026-12-31",
    },
    {
        "title": "全栈开发工程师", "company": "阿里巴巴", "salary": "30K-40K", "location": "杭州",
        "experience": "5年以上", "education": "本科及以上", "job_type": "全职", "logo": "/logos/alibaba.svg",
        "tags": ["JavaScript", "Node.js", "React", "Java", "Docker", "Kubernetes"],
        "description": "负责公司核心业务项目的全栈研发与架构演进，解决高并发与复杂交互难题。",
        "responsibilities": ["负责前后端架构设计与核心代码编写", "主导性能瓶颈排查与稳定性治理", "推进工程化与自动化部署落地"],
        "requirements": ["本科及以上学历，5年以上研发经验", "精通 React/Vue 及至少一门后端语言", "熟悉 Docker、Kubernetes 与分布式系统"],
        "benefits": ["五险一金", "年终奖", "股票期权", "免费三餐", "班车接送"],
        "company_info": "阿里巴巴集团是全球领先的数字商业与云计算科技公司。",
        "base_match_rate": 85, "publish_date": "2026-11-05", "deadline": "2026-12-31",
    },
    {
        "title": "Web前端工程师", "company": "腾讯", "salary": "20K-30K", "location": "深圳",
        "experience": "2-4年", "education": "本科及以上", "job_type": "全职", "logo": "/logos/tencent.svg",
        "tags": ["HTML5", "CSS3", "JavaScript", "Vue", "Webpack", "TypeScript"],
        "description": "负责腾讯核心产品 Web 端研发，持续打磨流畅的交互体验与首屏加载性能。",
        "responsibilities": ["负责核心业务页面与组件库开发", "与设计与后端紧密协作落地产品需求", "持续优化 Web 性能与监控指标"],
        "requirements": ["计算机相关专业本科及以上", "2-4年前端经验，熟练掌握 Vue/TypeScript", "具备良好的工程素养与沟通能力"],
        "benefits": ["五险一金", "年终奖", "带薪年假", "班车接送", "免费午餐", "健身房"],
        "company_info": "腾讯是中国领先的互联网科技公司，致力于通过科技服务提升人类生活品质。",
        "base_match_rate": 82, "publish_date": "2026-11-08", "deadline": "2026-12-31",
    },
    {
        "title": "前端架构师", "company": "美团", "salary": "35K-45K", "location": "北京",
        "experience": "5年以上", "education": "本科及以上", "job_type": "全职", "logo": "/logos/meituan.svg",
        "tags": ["Vue3", "React", "TypeScript", "微前端", "性能优化", "工程化"],
        "description": "负责美团前端技术架构设计与演进，制定前端规范与低代码/工程化基础设施。",
        "responsibilities": ["负责中大型前端技术架构规划", "攻克高复杂度性能与稳定性挑战", "指导团队成员提升工程能力"],
        "requirements": ["5年以上前端研发与架构经验", "精通 Vue3/React/Vite/微前端体系", "具备大型团队技术影响力"],
        "benefits": ["五险一金", "年终奖", "带薪年假", "健身房", "定期团建"],
        "company_info": "美团是中国领先的科技零售与生活服务平台。",
        "base_match_rate": 88, "publish_date": "2026-11-10", "deadline": "2026-12-31",
    },
    {
        "title": "后端架构师 (Java/Python/Go)", "company": "京东", "salary": "28K-42K", "location": "北京",
        "experience": "3-5年", "education": "本科及以上", "job_type": "全职", "logo": "/logos/jd.svg",
        "tags": ["Java", "Python", "MySQL", "Redis", "微服务", "高并发"],
        "description": "负责核心交易与供应链后端系统研发，支撑大促高并发高可用架构。",
        "responsibilities": ["主导高并发分布式服务设计与开发", "优化数据库索引、缓存与消息队列链路", "保障核心系统 99.99% 可用性"],
        "requirements": ["3-5年后端研发经验，精通 Java/Python/Go 之一", "深入理解 MySQL、Redis、Kafka 底层原理", "有高并发线上治理经验优先"],
        "benefits": ["五险一金", "年终奖", "员工折扣", "免费午餐", "健身房"],
        "company_info": "京东是中国领先的以供应链为基础的技术与服务企业。",
        "base_match_rate": 80, "publish_date": "2026-11-12", "deadline": "2026-12-31",
    },
]


def seed_extended_data(db: Session) -> None:
    """Idempotently seed P2 game levels, achievements, community, courses, and job postings."""
    if db.query(GameLevel).count() == 0:
        for lv in GAME_LEVELS_SEED:
            db.add(GameLevel(**lv))
        db.commit()

    if db.query(Achievement).count() == 0:
        for ach in ACHIEVEMENTS_SEED:
            db.add(Achievement(**ach))
        db.commit()

    if db.query(CommunityTopic).count() == 0:
        topics = []
        for t in COMMUNITY_TOPICS_SEED:
            obj = CommunityTopic(**t)
            db.add(obj)
            topics.append(obj)
        db.flush()
        first_topic_id = topics[0].id if topics else None
        for p in COMMUNITY_POSTS_SEED:
            comments = p["comments"]
            post_obj = CommunityPost(
                author_name=p["author_name"],
                author_avatar=p["author_avatar"],
                post_type=p["post_type"],
                topic_id=first_topic_id,
                content=p["content"],
                is_anonymous=p["is_anonymous"],
                likes=p["likes"],
                comments_count=len(comments),
            )
            db.add(post_obj)
            db.flush()
            for c in comments:
                db.add(PostComment(post_id=post_obj.id, author_name=c["author_name"], content=c["content"]))
        db.commit()

    if db.query(WisdomCourse).count() == 0:
        for course in WISDOM_COURSES_SEED:
            db.add(WisdomCourse(**course))
        db.commit()

    if db.query(JobPosting).count() == 0:
        for job in JOB_POSTINGS_SEED:
            db.add(JobPosting(**job))
        db.commit()
