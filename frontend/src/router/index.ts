import { createRouter, createWebHistory } from "vue-router";
import Home from "../views/Home.vue";
import Login from "../views/Login.vue";
import Interview from "../views/Interview.vue";
import Profile from "../views/Profile.vue";
import Matching from "../views/Matching.vue";
import Growth from "../views/Growth.vue";
import Community from "../views/Community.vue";
import Knowledge from "../views/Knowledge.vue";
import GameInterview from "../views/GameInterview.vue";
import LevelDetail from "../views/LevelDetail.vue";
import LevelChallenge from "../views/LevelChallenge.vue";
import Report from "../views/Report.vue";
import JobSpecificQuestionBank from "../views/JobSpecificQuestionBank.vue";
import Practice from "../views/Practice.vue";
import PathPractice from "../views/PathPractice.vue";
import { useUserStore } from "../stores/user";

const routes = [
  {
    path: "/",
    name: "Home",
    component: Home,
    meta: { title: "首页", hideSidebar: true },
  },
  {
    path: "/login",
    name: "Login",
    component: Login,
    meta: { title: "登录", hideSidebar: true },
  },
  {
    path: "/interview",
    name: "Interview",
    component: Interview,
    meta: { title: "面试实战", requiresAuth: true },
  },
  {
    path: "/job-specific-question-bank",
    name: "JobSpecificQuestionBank",
    component: JobSpecificQuestionBank,
    meta: { title: "岗位专属题库", requiresAuth: true },
  },
  {
    path: "/game-interview",
    name: "GameInterview",
    component: GameInterview,
    meta: { title: "游戏式面试", requiresAuth: true },
  },
  {
    path: "/game-interview/level/:id/detail",
    name: "LevelDetail",
    component: LevelDetail,
    meta: { title: "关卡详情", requiresAuth: true },
  },
  {
    path: "/game-interview/level/:id",
    name: "LevelChallenge",
    component: LevelChallenge,
    meta: { title: "关卡挑战", requiresAuth: true },
  },
  {
    path: "/matching",
    name: "Matching",
    component: Matching,
    meta: { title: "岗位匹配", requiresAuth: true },
  },
  {
    path: "/growth",
    name: "Growth",
    component: Growth,
    meta: { title: "能力提升", requiresAuth: true },
  },
  {
    path: "/community",
    name: "Community",
    component: Community,
    meta: { title: "面试社区", requiresAuth: true },
  },
  {
    path: "/knowledge",
    name: "Knowledge",
    component: Knowledge,
    meta: { title: "知识库", requiresAuth: true },
  },
  {
    path: "/profile",
    name: "Profile",
    component: Profile,
    meta: { title: "个人中心", requiresAuth: true },
  },
  {
    path: "/report",
    name: "Report",
    component: Report,
    meta: { title: "面试报告", requiresAuth: true },
  },
  {
    path: "/practice/:id",
    name: "Practice",
    component: Practice,
    meta: { title: "练习", requiresAuth: true },
  },
  {
    path: "/path-practice",
    name: "PathPractice",
    component: PathPractice,
    meta: { title: "专项通关路径", requiresAuth: true },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach(async (to, _from, next) => {
  const userStore = useUserStore();
  await userStore.ensureInitialized();

  const requiresAuth = Boolean(to.meta.requiresAuth);

  if (requiresAuth && !userStore.isLoggedIn) {
    next({ path: "/login", query: { redirect: to.fullPath } });
  } else if (to.path === "/login" && userStore.isLoggedIn) {
    const redirect = typeof to.query.redirect === "string" ? to.query.redirect : "/interview";
    next(redirect);
  } else {
    document.title = `${to.meta.title || "面面俱到"} | 面面俱到`;
    next();
  }
});

export default router;
