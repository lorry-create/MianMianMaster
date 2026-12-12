from sqlalchemy.orm import Session
from src.core.security import get_password_hash
from src.models.user import User
from src.models.business import (
    InterviewConfig,
    AIStrategy,
    QuestionBank,
    Question,
    KnowledgeCategory,
    KnowledgeTopic,
    KnowledgeResource,
    AssessmentQuestion,
    LearningPath,
    PathStep,
)


DEMO_USERS = [
    {
        "username": "13800138000",
        "email": "zhang@mmjd.cn",
        "password": "123456",
        "name": "张同学",
        "skills": ["Vue3", "React", "TypeScript", "前端开发"],
        "major": "计算机科学与技术",
        "grade": "大四",
        "school": "北京大学",
        "phone": "13800138000",
        "bio": "2年前端开发经验，参与过多个企业级项目",
    },
    {
        "username": "demo@mmjd.cn",
        "email": "demo@mmjd.cn",
        "password": "demo123",
        "name": "演示账号",
        "skills": ["Vue3", "Python", "FastAPI", "系统设计"],
        "major": "软件工程",
        "grade": "研二",
        "school": "清华大学",
        "phone": "13900139000",
        "bio": "全栈开发学习者，正在备战大厂春招",
    },
]

QUESTION_BANKS = [
    {"name": "前端开发高频题库", "job_category": "frontend", "icon": "Languages", "difficulty": "medium", "description": "专注于Web前端技术，包括HTML、CSS、JavaScript、Vue3、React与性能优化"},
    {"name": "后端架构高频题库", "job_category": "backend", "icon": "Server", "difficulty": "hard", "description": "专注于服务器端技术，包括数据库、分布式系统、高并发与API设计"},
    {"name": "产品经理实战题库", "job_category": "product", "icon": "Briefcase", "difficulty": "medium", "description": "专注于产品规划、用户调研、需求分析与商业化增长"},
    {"name": "人工智能算法题库", "job_category": "ai", "icon": "Brain", "difficulty": "hard", "description": "专注于机器学习、深度学习、Transformer与大模型工程"},
    {"name": "UI/UX 设计题库", "job_category": "uiux", "icon": "Palette", "difficulty": "easy", "description": "专注于用户界面、交互设计与用户体验研究"},
    {"name": "市场营销与综合题库", "job_category": "marketing", "icon": "TrendingUp", "difficulty": "medium", "description": "专注于市场策略、内容营销、行为面试与压力应对"},
]

SEED_QUESTIONS = [
    # Frontend Technical - Easy
    {
        "job_category": "frontend", "sub_category": "HTML/CSS", "question_type": "technical", "difficulty": "easy",
        "content": "请解释一下什么是 HTML5 语义化标签，以及它们的作用是什么？",
        "tags": ["HTML5", "语义化", "前端"],
        "standard_answer": "HTML5 语义化标签如 header、nav、main、article、section、footer 用有意义的标签表达页面结构。作用包括：1. 提升代码可读性与可维护性；2. 有利于 SEO 搜索引擎理解内容权重；3. 增强无障碍访问（屏幕阅读器支持）。",
        "explanation": "回答时可举例对比 div 嵌套与语义化结构，并强调 SEO 与可访问性价值。",
        "likes": 88, "views": 340,
    },
    {
        "job_category": "frontend", "sub_category": "CSS", "question_type": "technical", "difficulty": "easy",
        "content": "CSS 中的盒模型包括哪些部分？标准盒模型和 IE 盒模型有什么区别？",
        "tags": ["CSS", "盒模型", "前端"],
        "standard_answer": "盒模型由 content、padding、border、margin 四部分组成。标准盒模型（content-box）的 width/height 仅包含 content；IE 怪异盒模型（border-box）的 width/height 包含 content + padding + border，可通过 box-sizing 属性切换。",
        "explanation": "结合实际布局中 box-sizing: border-box 避免宽度溢出更易拿高分。",
        "likes": 96, "views": 410,
    },
    {
        "job_category": "frontend", "sub_category": "JavaScript", "question_type": "technical", "difficulty": "easy",
        "content": "JavaScript 中的闭包是什么？请举例说明它的应用场景。",
        "tags": ["JavaScript", "闭包", "作用域"],
        "standard_answer": "闭包是指函数能够记住并访问其词法作用域中的变量，即使该函数在词法作用域之外执行。常见应用：私有变量封装、函数柯里化、防抖节流、模块模式。需注意避免长期持有不必要引用导致内存泄漏。",
        "explanation": "说明词法作用域链 + 实际应用场景 + 内存注意事项。",
        "likes": 112, "views": 480,
    },
    {
        "job_category": "frontend", "sub_category": "JavaScript", "question_type": "technical", "difficulty": "easy",
        "content": "什么是 DOM 事件冒泡？如何阻止事件冒泡？",
        "tags": ["DOM", "事件冒泡", "JavaScript"],
        "standard_answer": "DOM 事件流包含捕获、目标、冒泡三个阶段。事件冒泡指事件从最具体的目标元素向上逐级传播到祖先节点。可通过 event.stopPropagation() 阻止冒泡，并可利用事件冒泡实现事件委托以减少监听器数量。",
        "explanation": "顺带提到事件委托（Event Delegation）是加分项。",
        "likes": 79, "views": 310,
    },
    {
        "job_category": "frontend", "sub_category": "JavaScript", "question_type": "technical", "difficulty": "easy",
        "content": "如何在 JavaScript 中实现继承？请简要说明几种常见的继承方式。",
        "tags": ["JavaScript", "原型链", "继承"],
        "standard_answer": "常见继承方式包括原型链继承、构造函数继承、组合继承、寄生组合继承以及 ES6 class extends（底层仍基于原型链与寄生组合继承）。",
        "explanation": "重点说明 prototype、__proto__ 与 ES6 class 的关系。",
        "likes": 84, "views": 295,
    },
    # Frontend Technical - Medium
    {
        "job_category": "frontend", "sub_category": "Vue3", "question_type": "technical", "difficulty": "medium",
        "content": "请解释一下 Vue3 中的 Composition API 与 Options API 的区别，以及各自的优缺点。",
        "tags": ["Vue3", "Composition API", "前端"],
        "standard_answer": "Options API 按 data/methods/computed 等选项组织代码，小型组件直观但在大型组件中同一业务逻辑容易分散；Composition API 通过 setup 与组合式函数（composables）按逻辑关注点聚合代码，复用清晰且对 TypeScript 类型推导更友好，支持更好的 Tree-shaking。",
        "explanation": "对比逻辑复用（mixin 缺陷 vs composable）和 TS 支持。",
        "likes": 135, "views": 560,
    },
    {
        "job_category": "frontend", "sub_category": "React", "question_type": "technical", "difficulty": "medium",
        "content": "React 中的虚拟 DOM 是什么？它是如何提高性能的？",
        "tags": ["React", "虚拟DOM", "Diff"],
        "standard_answer": "虚拟 DOM 是用 JavaScript 对象描述真实 DOM 结构的轻量级树。状态变化时先生成新虚拟树，通过 Diff 算法（同层比较、key 标识）计算最小变更集，再批量更新真实 DOM，减少频繁重排重绘并支持跨平台渲染。",
        "explanation": "指出虚拟 DOM 并非永远比手写原生快，而是保证可维护性与下限性能。",
        "likes": 118, "views": 490,
    },
    {
        "job_category": "frontend", "sub_category": "JavaScript", "question_type": "technical", "difficulty": "medium",
        "content": "请解释一下 JavaScript 中的异步编程方式，包括回调函数、Promise 和 async/await。",
        "tags": ["JavaScript", "Promise", "异步编程"],
        "standard_answer": "回调函数易产生回调地狱；Promise 通过 pending/fulfilled/rejected 状态与链式 .then/.catch 解决嵌套与错误捕获，支持 all/race/allSettled；async/await 是 Promise 的语法糖，让异步代码以同步方式编写，结合事件循环微任务队列执行。",
        "explanation": "结合 Event Loop（宏任务/微任务）说明执行顺序更完整。",
        "likes": 102, "views": 430,
    },
    {
        "job_category": "frontend", "sub_category": "性能优化", "question_type": "technical", "difficulty": "medium",
        "content": "如何优化前端页面的加载性能？请列举几种常见的优化策略。",
        "tags": ["性能优化", "前端", "CDN"],
        "standard_answer": "从网络、资源、渲染三层入手：1. 路由懒加载与代码分割、Tree-shaking；2. 开启 Gzip/Brotli 压缩、使用 CDN 与强缓存/协商缓存；3. 图片 WebP/懒加载、字体子集化；4. 减少重排重绘、关键 CSS 内联、使用 Lighthouse/FCP/LCP 指标监控。",
        "explanation": "按指标（FCP/LCP/CLS）和链路分层回答最有条理。",
        "likes": 125, "views": 520,
    },
    {
        "job_category": "frontend", "sub_category": "网络", "question_type": "technical", "difficulty": "medium",
        "content": "什么是跨域请求？如何解决跨域问题？",
        "tags": ["跨域", "CORS", "网络"],
        "standard_answer": "跨域受浏览器同源策略限制（协议、域名、端口任一不同）。常见方案：1. 后端配置 CORS 响应头（Access-Control-Allow-Origin 等）；2. 开发期 Vite/Webpack 代理与生产期 Nginx 反向代理；3. postMessage / WebSocket 等。",
        "explanation": "区分简单请求与预检请求（OPTIONS）。",
        "likes": 91, "views": 390,
    },
    # Frontend Technical - Hard
    {
        "job_category": "frontend", "sub_category": "Vue3", "question_type": "technical", "difficulty": "hard",
        "content": "请详细解释 Vue3 的响应式原理，包括 Proxy 的工作机制和与 Vue2 的 Object.defineProperty 的区别。",
        "tags": ["Vue3", "Proxy", "响应式"],
        "standard_answer": "Vue3 基于 ES6 Proxy 与 Reflect 拦截对象读写、删除和数组操作，通过 WeakMap -> Map -> Set 结构实现依赖收集（track）与派发更新（trigger），并采用惰性代理按需转换深层对象。相比 Vue2 的 Object.defineProperty，无需初始化递归遍历、原生支持新增/删除属性和数组索引变化，性能和内存表现更好。",
        "explanation": "提及 WeakMap 防止内存泄漏、Effect 调度与 Tree-shaking 优势。",
        "likes": 168, "views": 720,
    },
    {
        "job_category": "frontend", "sub_category": "架构设计", "question_type": "technical", "difficulty": "hard",
        "content": "如何设计一个可扩展的前端组件系统？请考虑组件的复用性、可维护性和性能。",
        "tags": ["组件库", "架构设计", "前端工程化"],
        "standard_answer": "核心包括：1. 分层设计（原子组件、业务组件、模板）与 Design Token 主题化；2. 明确 Props/Events/Slots 受控与非受控契约；3. TypeScript 严格类型与无障碍 ARIA 支持；4. 按需加载、ESM Tree-shaking、Storybook 文档与单元测试保障演进质量。",
        "explanation": "结合插槽扩展、主题变量与按需打包落地。",
        "likes": 114, "views": 440,
    },
    {
        "job_category": "frontend", "sub_category": "微前端", "question_type": "technical", "difficulty": "hard",
        "content": "前端中的微前端架构是什么？它的优缺点是什么？如何实现一个微前端应用？",
        "tags": ["微前端", "qiankun", "Module Federation"],
        "standard_answer": "微前端将大型单体前端拆分为可独立开发、独立部署的子应用，支持技术栈无关。优点是团队解耦和增量升级；缺点是带来沙箱隔离、样式冲突、公共依赖重复加载和通信复杂度。常见方案：qiankun（JS Proxy 沙箱 + CSS 隔离）、Webpack Module Federation、iframe/Web Components。",
        "explanation": "重点讲清 JS 沙箱、CSS 隔离和子应用通信机制。",
        "likes": 109, "views": 465,
    },
    {
        "job_category": "frontend", "sub_category": "监控", "question_type": "technical", "difficulty": "hard",
        "content": "如何设计一个高可用的前端监控系统？请考虑数据采集、存储和分析等方面。",
        "tags": ["前端监控", "SDK", "可观测性"],
        "standard_answer": "包含三大链路：1. 采集 SDK：监听 window.onerror、unhandledrejection、PerformanceObserver（FCP/LCP/FID）、接口耗时与用户行为面包屑；2. 上报策略：采样、批量合并、navigator.sendBeacon 防丢失与 SourceMap 源码还原；3. 后端聚合存储（ClickHouse/ES）与告警看板。",
        "explanation": "强调 sendBeacon、采样降噪与 SourceMap 定位。",
        "likes": 98, "views": 385,
    },
    {
        "job_category": "frontend", "sub_category": "WebAssembly", "question_type": "technical", "difficulty": "hard",
        "content": "请解释一下 WebAssembly 的工作原理，以及它在前端性能优化中的应用。",
        "tags": ["WebAssembly", "性能优化", "前端"],
        "standard_answer": "WebAssembly（Wasm）是一种面向浏览器的紧凑二进制指令格式，可将 C/C++/Rust 代码编译为接近原生速度运行的模块，与 JS 共享线性内存。适用于音视频编解码、图像滤镜、3D 渲染、CAD/Figma 等计算密集型场景。",
        "explanation": "指出 Wasm 适合 CPU 密集计算，而非直接替代高频 DOM 操作。",
        "likes": 87, "views": 320,
    },
    # Backend Technical
    {
        "job_category": "backend", "sub_category": "网络协议", "question_type": "technical", "difficulty": "easy",
        "content": "请解释一下 HTTP 协议的工作原理，包括请求方法、状态码和头部信息。",
        "tags": ["HTTP", "网络", "后端"],
        "standard_answer": "HTTP 是基于请求-响应模型的无状态应用层协议。常见方法有 GET/POST/PUT/DELETE/PATCH；状态码分为 1xx 信息、2xx 成功、3xx 重定向、4xx 客户端错误、5xx 服务端错误；头部用于传递认证、内容类型、缓存控制等元数据。",
        "explanation": "可补充 HTTPS TLS 握手与 HTTP/2 多路复用。",
        "likes": 95, "views": 400,
    },
    {
        "job_category": "backend", "sub_category": "API设计", "question_type": "technical", "difficulty": "easy",
        "content": "什么是 RESTful API？它的设计原则是什么？",
        "tags": ["RESTful", "API", "后端"],
        "standard_answer": "RESTful API 围绕资源设计：使用名词复数 URI 标识资源，用 HTTP 动词表达操作，保持无状态通信、统一接口与标准状态码，并支持版本控制、分页过滤与幂等性设计。",
        "explanation": "举例 GET/POST/PUT/DELETE 及幂等性。",
        "likes": 105, "views": 380,
    },
    {
        "job_category": "backend", "sub_category": "数据库", "question_type": "technical", "difficulty": "easy",
        "content": "数据库中的索引是什么？它是如何提高查询性能的？",
        "tags": ["数据库", "索引", "B+树"],
        "standard_answer": "索引是加速数据检索的数据结构（MySQL InnoDB 使用 B+ 树），通过有序键和低树高将全表扫描降为 O(logN) 磁盘 IO。需权衡写入维护开销、最左前缀原则和避免索引失效。",
        "explanation": "对比聚簇索引与二级索引（回表与覆盖索引）。",
        "likes": 115, "views": 460,
    },
    {
        "job_category": "backend", "sub_category": "数据库", "question_type": "technical", "difficulty": "easy",
        "content": "请解释一下什么是事务，以及事务的 ACID 特性。",
        "tags": ["事务", "ACID", "数据库"],
        "standard_answer": "事务是一组不可分割的数据库操作单元。ACID 指原子性（Atomicity，undo log）、一致性（Consistency）、隔离性（Isolation，MVCC/锁）、持久性（Durability，redo log）。",
        "explanation": "关联 redo/undo log 和 MVCC 更体现深度。",
        "likes": 108, "views": 435,
    },
    {
        "job_category": "backend", "sub_category": "缓存", "question_type": "technical", "difficulty": "easy",
        "content": "什么是缓存？为什么要使用缓存？常见的缓存策略有哪些？",
        "tags": ["缓存", "Redis", "后端"],
        "standard_answer": "缓存将高频热点数据存于高速内存（如 Redis）以降低延迟和数据库压力。常见策略有 Cache-Aside（旁路缓存）、Read/Write Through、Write Back；需防范缓存穿透、击穿和雪崩问题。",
        "explanation": "说明布隆过滤器、互斥锁和随机过期时间。",
        "likes": 101, "views": 415,
    },
    {
        "job_category": "backend", "sub_category": "并发", "question_type": "technical", "difficulty": "medium",
        "content": "如何设计一个高并发的后端系统？请考虑负载均衡、缓存和数据库优化等方面。",
        "tags": ["高并发", "负载均衡", "后端"],
        "standard_answer": "核心思路是分层削峰与水平扩展：1. 接入层 CDN + Nginx/LVS 负载均衡与限流熔断；2. 应用层无状态集群与多级缓存（本地+Redis）；3. 异步削峰引入消息队列（Kafka/RabbitMQ）；4. 数据层读写分离、索引优化与分库分表。",
        "explanation": "结合熔断降级和监控告警形成完整闭环。",
        "likes": 130, "views": 540,
    },
    {
        "job_category": "backend", "sub_category": "数据库", "question_type": "technical", "difficulty": "medium",
        "content": "请解释一下数据库的事务隔离级别，以及不同隔离级别可能导致的问题。",
        "tags": ["事务隔离", "MVCC", "MySQL"],
        "standard_answer": "标准隔离级别为读未提交（脏读）、读已提交（解决脏读，可能不可重复读）、可重复读（MySQL 默认，结合 MVCC 与间隙锁基本解决幻读）、串行化（最强隔离但并发最低）。",
        "explanation": "说明快照读与当前读的区别。",
        "likes": 122, "views": 495,
    },
    {
        "job_category": "backend", "sub_category": "消息队列", "question_type": "technical", "difficulty": "medium",
        "content": "什么是消息队列？它在分布式系统中的作用是什么？",
        "tags": ["消息队列", "Kafka", "分布式"],
        "standard_answer": "消息队列是异步通信中间件，核心作用为解耦、异步提速与流量削峰。工程中需重点保障消息不丢失（持久化+ACK）、消费幂等性以及顺序消息和死信队列处理。",
        "explanation": "结合订单超时、日志收集等真实场景说明。",
        "likes": 99, "views": 370,
    },
    {
        "job_category": "backend", "sub_category": "分布式", "question_type": "technical", "difficulty": "hard",
        "content": "请解释一下 CAP 定理，以及在分布式系统设计中如何权衡这三个特性。",
        "tags": ["CAP", "分布式", "一致性"],
        "standard_answer": "CAP 定理指出分布式系统在网络分区（P）发生时，无法同时满足强一致性（C）和高可用性（A），只能在 CP（如 etcd/ZooKeeper）与 AP（如 Cassandra/Eureka）间权衡；多数互联网业务采用 BASE 理论实现最终一致性。",
        "explanation": "说明 P 在分布式网络中不可避免，所以核心是 C 与 A 的取舍。",
        "likes": 141, "views": 580,
    },
    {
        "job_category": "backend", "sub_category": "微服务", "question_type": "technical", "difficulty": "hard",
        "content": "如何设计一个可伸缩的微服务架构？请考虑服务发现、负载均衡和容错等方面。",
        "tags": ["微服务", "架构设计", "高可用"],
        "standard_answer": "按领域边界（DDD）合理拆分服务，配套 API 网关、注册中心（Nacos/Consul）、配置中心、熔断限流（Sentinel）、链路追踪（OpenTelemetry）及容器编排（Kubernetes HPA）实现弹性伸缩与故障隔离。",
        "explanation": "强调分布式事务（Saga/TCC/本地消息表）与可观测性。",
        "likes": 128, "views": 510,
    },
    # Product Technical
    {
        "job_category": "product", "sub_category": "用户研究", "question_type": "technical", "difficulty": "easy",
        "content": "如何进行用户调研？常见的用户调研方法有哪些？",
        "tags": ["用户调研", "产品经理", "需求分析"],
        "standard_answer": "明确调研目标与目标人群后，结合定性与定量方法：定性包含深度访谈、可用性测试、焦点小组以挖掘“为什么”；定量包含问卷调研、埋点数据分析与 A/B 测试以验证规模和优先级。",
        "explanation": "强调定性找洞察、定量做验证。",
        "likes": 85, "views": 320,
    },
    {
        "job_category": "product", "sub_category": "产品规划", "question_type": "technical", "difficulty": "medium",
        "content": "如何进行产品规划与制定 Roadmap？请考虑市场分析、用户需求和技术可行性等方面。",
        "tags": ["产品规划", "Roadmap", "产品经理"],
        "standard_answer": "先对齐公司战略与北极星指标，通过竞品分析与用户痛点收集需求池，采用 RICE/KANO 模型评估价值与研发成本排定优先级，按季度输出可衡量里程碑的 Roadmap 并与研发设计保持同步迭代。",
        "explanation": "展示优先级评估框架（如 RICE）和跨部门对齐能力。",
        "likes": 92, "views": 360,
    },
    {
        "job_category": "product", "sub_category": "增长策略", "question_type": "technical", "difficulty": "hard",
        "content": "如何应对产品的增长瓶颈？请分析可能的原因并提出解决方案。",
        "tags": ["产品增长", "AARRR", "数据分析"],
        "standard_answer": "使用 AARRR 漏斗定位瓶颈环节（获客成本上升、激活转化低、留存流失还是变现受阻），结合用户分群与留存曲线识别核心价值缺口，通过产品核心体验优化、新渠道拓展、精细化运营及第二增长曲线突破瓶颈。",
        "explanation": "以数据归因先行，避免拍脑袋做功能。",
        "likes": 104, "views": 405,
    },
    # AI Technical
    {
        "job_category": "ai", "sub_category": "机器学习", "question_type": "technical", "difficulty": "easy",
        "content": "请解释一下监督学习和无监督学习的区别，以及各自的应用场景。",
        "tags": ["机器学习", "AI", "算法"],
        "standard_answer": "监督学习使用带标签数据训练映射关系，应用于分类（垃圾邮件检测、图像识别）与回归（房价预测）；无监督学习从未标注数据中发现潜在结构，应用于聚类（用户分群）、降维（PCA）与异常检测。",
        "explanation": "可顺带补充自监督学习在大模型预训练中的作用。",
        "likes": 94, "views": 355,
    },
    {
        "job_category": "ai", "sub_category": "机器学习", "question_type": "technical", "difficulty": "medium",
        "content": "如何处理机器学习中的过拟合问题？常见的解决方法有哪些？",
        "tags": ["过拟合", "正则化", "机器学习"],
        "standard_answer": "过拟合表现为训练误差低而验证误差高。解决方法：1. 数据层面：扩充数据、数据增强；2. 模型层面：降低复杂度、L1/L2 正则化、Dropout、Weight Decay；3. 训练层面：交叉验证、早停（Early Stopping）与集成学习。",
        "explanation": "从偏差-方差权衡（Bias-Variance Tradeoff）解释本质。",
        "likes": 110, "views": 420,
    },
    {
        "job_category": "ai", "sub_category": "深度学习", "question_type": "technical", "difficulty": "hard",
        "content": "请详细解释 Transformer 模型的工作原理，以及它在自然语言处理中的应用。",
        "tags": ["Transformer", "注意力机制", "大模型"],
        "standard_answer": "Transformer 摒弃循环结构，核心基于多头自注意力（Multi-Head Self-Attention）并行捕捉全局长距离依赖，配合位置编码、残差连接、LayerNorm 与前馈网络组成 Encoder-Decoder 架构。衍生出 BERT（Encoder）、GPT（Decoder）等大模型范式。",
        "explanation": "重点说明 Scaled Dot-Product Attention 的缩放因子 sqrt(d_k) 与 KV Cache 推理加速。",
        "likes": 156, "views": 640,
    },
    # Behavioral
    {
        "job_category": "general", "sub_category": "团队协作", "question_type": "behavioral", "difficulty": "easy",
        "content": "当团队中出现意见分歧时，你是如何处理的？",
        "tags": ["团队协作", "沟通", "行为面试"],
        "standard_answer": "保持开放倾听，先对齐共同业务目标，再将分歧聚焦到客观事实与数据指标上；针对不同方案列出收益、风险与成本对比，必要时通过小范围原型或 A/B 实验验证，达成共识后全力推进。",
        "explanation": "使用 STAR 法则举一个真实项目中的技术或需求分歧案例。",
        "likes": 89, "views": 330,
    },
    {
        "job_category": "general", "sub_category": "团队协作", "question_type": "behavioral", "difficulty": "medium",
        "content": "请描述一次团队项目遇到挫折或失败的经历，你从中学到了什么？",
        "tags": ["复盘能力", "抗压", "行为面试"],
        "standard_answer": "客观交代项目背景与暴露的问题（避免甩锅他人），重点描述你如何止损、组织复盘定位根因，并沉淀出可复用的流程/监控改进措施，最终在后续项目中验证了改进效果。",
        "explanation": "面试官最看重责任担当、复盘深度和后续改进落地。",
        "likes": 97, "views": 365,
    },
    {
        "job_category": "general", "sub_category": "问题解决", "question_type": "behavioral", "difficulty": "medium",
        "content": "请描述一次你在时间紧迫的情况下解决复杂难题的经历。",
        "tags": ["问题解决", "时间管理", "STAR"],
        "standard_answer": "用 STAR 法则阐述：紧迫截止时间与核心目标 -> 快速拆解关键路径与非核心需求 -> 聚焦高优先级根因并高效协同 -> 按时交付并量化最终成果。",
        "explanation": "突出优先级判断与跨角色推进能力。",
        "likes": 93, "views": 345,
    },
    {
        "job_category": "general", "sub_category": "领导力", "question_type": "behavioral", "difficulty": "hard",
        "content": "请描述一次你在项目推进中做出艰难权衡或推动变革的经历。",
        "tags": ["领导力", "决策", "行为面试"],
        "standard_answer": "清晰说明当时的多重约束（进度、质量、成本或组织阻力），展示你如何调研关键干系人诉求、设计渐进式落地路径并承担决策责任，最后用业务指标证明变革价值。",
        "explanation": "体现全局视野与影响他人的能力。",
        "likes": 86, "views": 300,
    },
    {
        "job_category": "general", "sub_category": "沟通表达", "question_type": "behavioral", "difficulty": "easy",
        "content": "你如何向非技术人员清晰解释一个复杂的技术方案或限制？",
        "tags": ["沟通能力", "跨团队", "行为面试"],
        "standard_answer": "避免堆砌术语，先从对方关心的业务价值、用户体验和上线排期切入，用生活化类比和可视化图示解释方案差异与风险，给出 2-3 个可选择的折中方案辅助决策。",
        "explanation": "核心是换位思考与面向业务目标沟通。",
        "likes": 82, "views": 290,
    },
    # Pressure
    {
        "job_category": "general", "sub_category": "危机应对", "question_type": "pressure", "difficulty": "medium",
        "content": "如果你的项目在上线前 24 小时发现严重缺陷，你会如何处理？",
        "tags": ["压力面试", "应急响应", "决策"],
        "standard_answer": "1. 立即止损评估影响面与严重等级；2. 第一时间同步项目经理与核心干系人；3. 评估快速修复、功能降级/开关关闭或延期上线三种方案；4. 集中核心人力修复并加强回归测试，上线后持续监控并做根因复盘。",
        "explanation": "考察临危不乱、透明沟通与风险兜底意识。",
        "likes": 103, "views": 410,
    },
    {
        "job_category": "general", "sub_category": "批判性提问", "question_type": "pressure", "difficulty": "easy",
        "content": "为什么我们应该录用你而不是其他经验更丰富的候选人？",
        "tags": ["压力面试", "个人优势", "求职动机"],
        "standard_answer": "不贬低他人，而是聚焦自身与岗位的高度匹配：1. 扎实的核心技术栈与相关实战成果；2. 快速学习与强自驱力，能迅速融入并产生价值；3. 对团队业务方向的深入了解与长期投入意愿。",
        "explanation": "自信、真诚、用具体作品和成果说话。",
        "likes": 95, "views": 375,
    },
    {
        "job_category": "general", "sub_category": "冲突处理", "question_type": "pressure", "difficulty": "medium",
        "content": "如果你的直属上级要求你按一个你认为存在明显隐患的方案执行，你会如何处理？",
        "tags": ["向上管理", "压力面试", "沟通"],
        "standard_answer": "先确认上级做出该决策背后的业务背景与约束（避免信息差）；再私下用数据和具体风险点客观呈现隐患，并附上可行的替代方案；若在充分沟通后上级仍拍板执行，则在执行中做好监控与兜底预案。",
        "explanation": "展现专业原则性与成熟职场沟通的平衡。",
        "likes": 91, "views": 350,
    },
    {
        "job_category": "general", "sub_category": "时间压力", "question_type": "pressure", "difficulty": "hard",
        "content": "当多个核心业务方同时给你分配紧急需求，且资源严重不足时，你会如何应对？",
        "tags": ["优先级排序", "高压应对", "项目管理"],
        "standard_answer": "先梳理全部需求的业务影响、截止时间与依赖关系（重要紧急矩阵），提出清晰排期建议后拉齐各方与上级达成优先级共识；对次要需求提供最小可行替代方案或拆分排期，确保最核心目标高质量交付。",
        "explanation": "核心是“不盲目全接，也不消极拒绝”，通过透明化排期向上对齐。",
        "likes": 88, "views": 315,
    },
    # UI/UX & Marketing
    {
        "job_category": "uiux", "sub_category": "用户体验", "question_type": "behavioral", "difficulty": "easy",
        "content": "如何进行用户旅程映射（User Journey Map）并发现体验痛点？",
        "tags": ["UX设计", "用户旅程", "交互设计"],
        "standard_answer": "明确典型用户画像与目标场景，梳理触点阶段、用户行为、情绪波动与系统反馈，定位情绪低谷与转化断点，输出高性价比的体验优化方案并跟踪指标变化。",
        "explanation": "结合具体产品改版案例更佳。",
        "likes": 78, "views": 280,
    },
    {
        "job_category": "marketing", "sub_category": "增长运营", "question_type": "behavioral", "difficulty": "medium",
        "content": "如何从零制定一份社交媒体内容营销策略并评估 ROI？",
        "tags": ["内容营销", "社交媒体", "ROI"],
        "standard_answer": "明确核心转化目标与目标受众画像，匹配渠道调性制定内容矩阵（种草、干货、案例），设定曝光/互动/线索转化漏斗 KPI，通过小预算测试快速迭代高转化选题并持续核算获客成本与 ROI。",
        "explanation": "强调数据闭环与内容差异化。",
        "likes": 74, "views": 260,
    },
]

ASSESSMENT_QUESTIONS_SEED = [
    {"assessment_type": "jobSkill", "category": "岗位技能", "subcategory": "前端开发", "question": "您熟悉哪些前端框架？", "question_type": "multiple", "options": [{"value": "vue", "label": "Vue", "score": 1}, {"value": "react", "label": "React", "score": 1}, {"value": "angular", "label": "Angular", "score": 1}, {"value": "svelte", "label": "Svelte", "score": 1}, {"value": "other", "label": "其他", "score": 0.5}], "weight": 5, "description": "前端框架是现代前端开发的核心工具，熟悉多种框架会增加您的竞争力。", "sort_order": 1},
    {"assessment_type": "jobSkill", "category": "岗位技能", "subcategory": "前端开发", "question": "您的前端开发经验有多少年？", "question_type": "single", "options": [{"value": "1", "label": "1年以下", "score": 1}, {"value": "2", "label": "1-2年", "score": 2}, {"value": "3", "label": "3-5年", "score": 3}, {"value": "5", "label": "5年以上", "score": 4}], "weight": 5, "description": "开发经验是评估技术能力的重要指标。", "sort_order": 2},
    {"assessment_type": "jobSkill", "category": "岗位技能", "subcategory": "前端开发", "question": "您熟悉TypeScript吗？", "question_type": "single", "options": [{"value": "0", "label": "不熟悉", "score": 0}, {"value": "1", "label": "了解基本概念", "score": 1}, {"value": "2", "label": "能够使用", "score": 2}, {"value": "3", "label": "熟练使用", "score": 3}], "weight": 4, "description": "TypeScript已成为现代前端开发的标准工具，掌握它会提高代码质量。", "sort_order": 3},
    {"assessment_type": "jobSkill", "category": "岗位技能", "subcategory": "前端开发", "question": "您了解前端性能优化吗？", "question_type": "single", "options": [{"value": "0", "label": "不了解", "score": 0}, {"value": "1", "label": "了解基本概念", "score": 1}, {"value": "2", "label": "有实际优化经验", "score": 2}, {"value": "3", "label": "精通性能优化策略", "score": 3}], "weight": 4, "description": "性能优化是前端开发的重要能力，直接影响用户体验。", "sort_order": 4},
    {"assessment_type": "jobSkill", "category": "岗位技能", "subcategory": "后端开发", "question": "您熟悉哪些后端编程语言？", "question_type": "multiple", "options": [{"value": "java", "label": "Java", "score": 1}, {"value": "python", "label": "Python", "score": 1}, {"value": "nodejs", "label": "Node.js", "score": 1}, {"value": "go", "label": "Go", "score": 1}, {"value": "php", "label": "PHP", "score": 1}, {"value": "other", "label": "其他", "score": 0.5}], "weight": 5, "description": "后端编程语言是后端开发的基础，熟悉多种语言会增加您的适应性。", "sort_order": 5},
    {"assessment_type": "jobSkill", "category": "岗位技能", "subcategory": "后端开发", "question": "您熟悉哪些数据库系统？", "question_type": "multiple", "options": [{"value": "mysql", "label": "MySQL", "score": 1}, {"value": "postgresql", "label": "PostgreSQL", "score": 1}, {"value": "mongodb", "label": "MongoDB", "score": 1}, {"value": "redis", "label": "Redis", "score": 1}, {"value": "other", "label": "其他", "score": 0.5}], "weight": 4, "description": "数据库是后端系统的核心组件，熟悉多种数据库系统会提高您的设计能力。", "sort_order": 6},
    {"assessment_type": "jobSkill", "category": "岗位技能", "subcategory": "后端开发", "question": "您有API设计经验吗？", "question_type": "single", "options": [{"value": "0", "label": "没有", "score": 0}, {"value": "1", "label": "了解RESTful API", "score": 1}, {"value": "2", "label": "有实际设计经验", "score": 2}, {"value": "3", "label": "精通API设计原则", "score": 3}], "weight": 4, "description": "API设计是后端开发的重要技能，良好的API设计会提高系统的可维护性。", "sort_order": 7},
    {"assessment_type": "psychological", "category": "职业心理", "subcategory": "工作动机", "question": "您选择当前职业的主要动机是什么？", "question_type": "single", "options": [{"value": "0", "label": "薪资待遇", "score": 1}, {"value": "1", "label": "个人兴趣", "score": 2}, {"value": "2", "label": "职业发展", "score": 2}, {"value": "3", "label": "社会价值", "score": 2}], "weight": 3, "description": "了解您的工作动机有助于找到更适合的职业发展路径。", "sort_order": 8},
    {"assessment_type": "psychological", "category": "职业心理", "subcategory": "压力管理", "question": "当工作压力较大时，您通常会如何应对？", "question_type": "single", "options": [{"value": "0", "label": "感到焦虑，难以应对", "score": 0}, {"value": "1", "label": "尝试放松，调整心态", "score": 1}, {"value": "2", "label": "制定计划，逐步解决", "score": 2}, {"value": "3", "label": "将压力转化为动力", "score": 3}], "weight": 3, "description": "压力管理能力是职业成功的重要因素。", "sort_order": 9},
    {"assessment_type": "psychological", "category": "职业心理", "subcategory": "职业价值观", "question": "在选择工作时，您最看重什么？", "question_type": "multiple", "options": [{"value": "salary", "label": "薪资水平"}, {"value": "growth", "label": "成长空间"}, {"value": "culture", "label": "企业文化"}, {"value": "balance", "label": "工作生活平衡"}, {"value": "impact", "label": "工作影响力"}, {"value": "stability", "label": "工作稳定性"}], "weight": 3, "description": "职业价值观会影响您的职业满意度和长期发展。", "sort_order": 10},
    {"assessment_type": "psychological", "category": "职业心理", "subcategory": "自我认知", "question": "您如何评价自己的学习能力？", "question_type": "single", "options": [{"value": "0", "label": "学习速度较慢", "score": 0}, {"value": "1", "label": "学习能力一般", "score": 1}, {"value": "2", "label": "学习能力较强", "score": 2}, {"value": "3", "label": "学习能力突出", "score": 3}], "weight": 3, "description": "自我认知是职业发展的基础，准确的自我评估有助于制定合理的发展计划。", "sort_order": 11},
    {"assessment_type": "technical", "category": "综合技术", "subcategory": "技术广度", "question": "您了解哪些技术领域？", "question_type": "multiple", "options": [{"value": "frontend", "label": "前端开发", "score": 1}, {"value": "backend", "label": "后端开发", "score": 1}, {"value": "mobile", "label": "移动开发", "score": 1}, {"value": "devops", "label": "DevOps", "score": 1}, {"value": "ai", "label": "人工智能", "score": 1}, {"value": "security", "label": "网络安全", "score": 1}], "weight": 4, "description": "技术广度反映了您的综合技术能力和适应性。", "sort_order": 12},
    {"assessment_type": "technical", "category": "综合技术", "subcategory": "技术深度", "question": "在您的专业领域，您的技术深度如何？", "question_type": "single", "options": [{"value": "0", "label": "了解基本概念", "score": 1}, {"value": "1", "label": "能够应用现有技术", "score": 2}, {"value": "2", "label": "能够解决复杂问题", "score": 3}, {"value": "3", "label": "能够创新和优化技术", "score": 4}], "weight": 4, "description": "技术深度反映了您在专业领域的精通程度。", "sort_order": 13},
    {"assessment_type": "technical", "category": "综合技术", "subcategory": "问题解决", "question": "当遇到技术难题时，您通常会怎么做？", "question_type": "single", "options": [{"value": "0", "label": "寻求他人帮助", "score": 0.5}, {"value": "1", "label": "查阅文档", "score": 1}, {"value": "2", "label": "尝试不同解决方案", "score": 2}, {"value": "3", "label": "分析问题根因并系统性解决", "score": 3}], "weight": 4, "description": "问题解决能力是技术人员的核心能力之一。", "sort_order": 14},
    {"assessment_type": "technical", "category": "综合技术", "subcategory": "持续学习", "question": "您如何保持技术知识的更新？", "question_type": "multiple", "options": [{"value": "docs", "label": "阅读官方文档", "score": 1}, {"value": "blog", "label": "阅读技术博客", "score": 1}, {"value": "course", "label": "参加在线课程", "score": 1}, {"value": "community", "label": "参与技术社区", "score": 1}, {"value": "conference", "label": "参加技术会议", "score": 1}, {"value": "project", "label": "通过项目实践学习", "score": 1}], "weight": 3, "description": "持续学习能力是技术人员保持竞争力的关键。", "sort_order": 15},
    {"assessment_type": "psychological", "category": "性格测评", "subcategory": "MBTI", "question": "在社交场合中，您更倾向于：", "question_type": "single", "options": [{"value": "E", "label": "外向，喜欢与人交流", "score": 1}, {"value": "I", "label": "内向，喜欢独处思考", "score": 0}], "weight": 2, "description": "了解您的性格倾向有助于找到更适合的工作环境。", "sort_order": 16},
    {"assessment_type": "psychological", "category": "性格测评", "subcategory": "MBTI", "question": "您获取信息的方式更倾向于：", "question_type": "single", "options": [{"value": "S", "label": "通过感官，注重事实和细节", "score": 1}, {"value": "N", "label": "通过直觉，注重可能性和未来", "score": 0}], "weight": 2, "description": "不同的信息获取方式适合不同类型的工作。", "sort_order": 17},
    {"assessment_type": "psychological", "category": "性格测评", "subcategory": "MBTI", "question": "您做决策的方式更倾向于：", "question_type": "single", "options": [{"value": "T", "label": "基于逻辑和客观分析", "score": 1}, {"value": "F", "label": "基于价值观和情感考虑", "score": 0}], "weight": 2, "description": "决策方式会影响您在团队中的角色和贡献。", "sort_order": 18},
    {"assessment_type": "psychological", "category": "性格测评", "subcategory": "MBTI", "question": "您的生活方式更倾向于：", "question_type": "single", "options": [{"value": "J", "label": "有计划，喜欢结构化", "score": 1}, {"value": "P", "label": "灵活，喜欢 spontaneity", "score": 0}], "weight": 2, "description": "生活方式偏好会影响您的工作风格和满意度。", "sort_order": 19},
    {"assessment_type": "learningPlan", "category": "学习计划", "subcategory": "学习目标", "question": "您的学习目标是什么？", "question_type": "multiple", "options": [{"value": "certification", "label": "获取认证"}, {"value": "skillUpgrade", "label": "技能提升"}, {"value": "careerChange", "label": "职业转型"}, {"value": "promotion", "label": "晋升加薪"}, {"value": "knowledge", "label": "知识拓展"}], "weight": 3, "description": "明确的学习目标有助于制定有效的学习计划。", "sort_order": 20},
    {"assessment_type": "learningPlan", "category": "学习计划", "subcategory": "学习时间", "question": "您每周能投入多少时间学习？", "question_type": "single", "options": [{"value": "0", "label": "1-5小时", "score": 1}, {"value": "1", "label": "6-10小时", "score": 2}, {"value": "2", "label": "11-20小时", "score": 3}, {"value": "3", "label": "20小时以上", "score": 4}], "weight": 3, "description": "学习时间投入会影响学习计划的制定和执行。", "sort_order": 21},
    {"assessment_type": "learningPlan", "category": "学习计划", "subcategory": "学习方式", "question": "您偏好哪种学习方式？", "question_type": "multiple", "options": [{"value": "online", "label": "在线课程"}, {"value": "book", "label": "书籍阅读"}, {"value": "project", "label": "项目实践"}, {"value": "mentor", "label": "导师指导"}, {"value": "community", "label": "社区交流"}], "weight": 3, "description": "不同的学习方式适合不同的学习内容和个人风格。", "sort_order": 22},
]

KNOWLEDGE_SEED = [
    {
        "name": "前端开发", "icon": "Layout", "color": "text-primary",
        "description": "HTML、CSS、JavaScript、框架技术等前端相关知识",
        "topics": [
            {"name": "Vue3 核心与响应式原理", "is_hot": True, "resource_count": 80},
            {"name": "React Hooks 与性能优化", "is_hot": True, "resource_count": 70},
            {"name": "前端工程化与构建工具", "is_hot": False, "resource_count": 45},
        ],
        "resources": [
            {"title": "Vue3 响应式底层原理深度解析", "resource_type": "文章", "level": "高级", "duration": "25分钟", "cover_url": "/covers/vue3.svg", "tags": ["Vue3", "Proxy", "响应式"], "summary": "系统剖析 Proxy/Reflect、依赖追踪与 Scheduler 调度机制。"},
            {"title": "前端性能优化全攻略", "resource_type": "视频课程", "level": "中级", "duration": "45分钟", "cover_url": "/covers/perf.svg", "tags": ["性能", "Web Vitals", "缓存"], "summary": "从 FCP/LCP 指标出发，手把手优化首屏与运行时性能。"},
        ],
    },
    {
        "name": "后端架构", "icon": "Database", "color": "text-auxiliary-orange",
        "description": "服务器端开发、数据库、API设计等后端技术",
        "topics": [
            {"name": "MySQL 索引优化与事务隔离", "is_hot": True, "resource_count": 65},
            {"name": "Redis 高并发缓存架构", "is_hot": True, "resource_count": 55},
            {"name": "微服务与 API 网关设计", "is_hot": False, "resource_count": 40},
        ],
        "resources": [
            {"title": "高并发后端架构演进实战", "resource_type": "实战项目", "level": "高级", "duration": "60分钟", "cover_url": "/covers/backend.svg", "tags": ["高并发", "Redis", "微服务"], "summary": "涵盖负载均衡、多级缓存、消息队列削峰与数据库读写分离。"},
        ],
    },
    {
        "name": "算法数据结构", "icon": "Cpu", "color": "text-auxiliary-green",
        "description": "排序、搜索、动态规划等算法与数据结构",
        "topics": [
            {"name": "动态规划高频题型拆解", "is_hot": True, "resource_count": 80},
            {"name": "二叉树与图论搜索", "is_hot": True, "resource_count": 60},
        ],
        "resources": [
            {"title": "动态规划：从入门到大厂实战题解", "resource_type": "文章", "level": "中级", "duration": "35分钟", "cover_url": "/covers/algo.svg", "tags": ["动态规划", "算法", "高频题"], "summary": "总结状态定义、转移方程与空间优化三大套路。"},
        ],
    },
    {
        "name": "面试技巧", "icon": "Award", "color": "text-auxiliary-orange",
        "description": "简历优化、行为面试、薪资谈判等",
        "topics": [
            {"name": "STAR 法则高分表达模板", "is_hot": True, "resource_count": 50},
            {"name": "技术简历量化与亮点提炼", "is_hot": True, "resource_count": 40},
        ],
        "resources": [
            {"title": "STAR 法则在行为面试中的高分应用", "resource_type": "文章", "level": "初级", "duration": "20分钟", "cover_url": "/covers/interview.svg", "tags": ["STAR", "行为面试", "沟通"], "summary": "教你把普通项目经历讲出技术深度与业务影响力。"},
        ],
    },
]

LEARNING_PATHS_SEED = [
    {
        "title": "前端高级工程师冲刺路径",
        "job_category": "frontend",
        "level": "中高级",
        "description": "围绕 Vue3/React 底层原理、TypeScript 类型体操、前端工程化与高并发性能优化系统突破。",
        "estimated_hours": 36,
        "tags": ["Vue3", "TypeScript", "工程化", "性能优化"],
        "steps": [
            {"step_order": 1, "title": "Vue3 响应式与编译优化精讲", "description": "吃透 Proxy、Effect 与 PatchFlag 靶向更新", "resource_type": "视频课程", "duration": "8小时"},
            {"step_order": 2, "title": "TypeScript 高级类型与工程实战", "description": "掌握泛型约束、条件类型与严格工程配置", "resource_type": "实战教程", "duration": "10小时"},
            {"step_order": 3, "title": "Vite/Webpack 构建优化与微前端", "description": "落地分包策略、CI/CD 流水线与微前端隔离", "resource_type": "项目实战", "duration": "10小时"},
            {"step_order": 4, "title": "大厂高频前端全真模拟冲刺", "description": "完成 3 轮 AI 深度追问面试并攻克全部薄弱项", "resource_type": "模拟面试", "duration": "8小时"},
        ],
    },
    {
        "title": "后端高并发与系统设计路径",
        "job_category": "backend",
        "level": "高级",
        "description": "从数据库索引与事务隔离到分布式缓存、消息队列与微服务高可用架构设计。",
        "estimated_hours": 42,
        "tags": ["MySQL", "Redis", "分布式", "微服务"],
        "steps": [
            {"step_order": 1, "title": "MySQL 索引、锁机制与 MVCC 深度解析", "description": "掌握慢查询调优与事务隔离实战", "resource_type": "专题课程", "duration": "12小时"},
            {"step_order": 2, "title": "Redis 缓存架构与消息队列削峰", "description": "攻克缓存一致性、穿透击穿与 Kafka 幂等消费", "resource_type": "实战项目", "duration": "14小时"},
            {"step_order": 3, "title": "分布式系统设计与高频场景演练", "description": "设计秒杀系统、短链服务与高可用网关", "resource_type": "模拟面试", "duration": "16小时"},
        ],
    },
]


def seed_database(db: Session) -> None:
    """Idempotently seed demo users, default configs, question banks, knowledge base, assessments, and learning paths."""
    # 1. Seed demo users
    for u in DEMO_USERS:
        existing = db.query(User).filter(
            (User.username == u["username"]) | (User.email == u["email"])
        ).first()
        if not existing:
            db.add(User(
                username=u["username"],
                email=u["email"],
                hashed_password=get_password_hash(u["password"]),
                name=u["name"],
                skills=u["skills"],
                major=u["major"],
                grade=u["grade"],
                school=u["school"],
                phone=u["phone"],
                bio=u["bio"],
                is_active=True,
            ))
    db.commit()

    # 2. Seed default InterviewConfig & AIStrategy
    if db.query(InterviewConfig).count() == 0:
        db.add(InterviewConfig(
            name="默认技术模拟面试配置",
            mode="technical",
            difficulty="medium",
            language="zh",
            job_title="frontend",
            video_resolution="1080p",
            audio_codec="opus",
            enable_recording=True,
            max_duration_minutes=45,
        ))
    if db.query(AIStrategy).count() == 0:
        db.add(AIStrategy(
            name="默认多维评估策略",
            model_name="mianmian-evaluator-v1",
            temperature=0.4,
            max_tokens=1024,
            system_prompt="你是一位资深技术面试官，请从专业知识深度、逻辑条理、项目实践与沟通表达四个维度客观评估候选人回答。",
            is_active=True,
        ))
    db.commit()

    # 3. Seed QuestionBanks & Questions
    if db.query(QuestionBank).count() == 0:
        bank_map = {}
        for b in QUESTION_BANKS:
            bank = QuestionBank(**b)
            db.add(bank)
            db.flush()
            bank_map[b["job_category"]] = bank.id
        for q in SEED_QUESTIONS:
            bank_id = bank_map.get(q["job_category"], bank_map.get("marketing"))
            db.add(Question(bank_id=bank_id, **q))
        db.commit()

    # 4. Seed Knowledge Base (P1)
    if db.query(KnowledgeCategory).count() == 0:
        for idx, cat in enumerate(KNOWLEDGE_SEED, start=1):
            cat_obj = KnowledgeCategory(
                name=cat["name"],
                icon=cat["icon"],
                color=cat["color"],
                description=cat["description"],
                sort_order=idx,
            )
            db.add(cat_obj)
            db.flush()
            first_topic_id = None
            for t_idx, t in enumerate(cat["topics"], start=1):
                t_obj = KnowledgeTopic(
                    category_id=cat_obj.id,
                    name=t["name"],
                    is_hot=t["is_hot"],
                    resource_count=t["resource_count"],
                    sort_order=t_idx,
                )
                db.add(t_obj)
                db.flush()
                if first_topic_id is None:
                    first_topic_id = t_obj.id
            for r in cat["resources"]:
                db.add(KnowledgeResource(
                    category_id=cat_obj.id,
                    topic_id=first_topic_id,
                    **r,
                ))
        db.commit()

    # 5. Seed Assessment Questions (P1)
    if db.query(AssessmentQuestion).count() == 0:
        for aq in ASSESSMENT_QUESTIONS_SEED:
            db.add(AssessmentQuestion(**aq))
        db.commit()

    # 6. Seed Learning Paths (P1)
    if db.query(LearningPath).count() == 0:
        for lp in LEARNING_PATHS_SEED:
            steps = lp["steps"]
            path_obj = LearningPath(
                title=lp["title"],
                job_category=lp["job_category"],
                level=lp["level"],
                description=lp["description"],
                estimated_hours=lp["estimated_hours"],
                tags=lp["tags"],
            )
            db.add(path_obj)
            db.flush()
            for s in steps:
                db.add(PathStep(path_id=path_obj.id, **s))
        db.commit()
