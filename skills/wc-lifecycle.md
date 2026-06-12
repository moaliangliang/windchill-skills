# wc-lifecycle: Windchill 生命周期/工作流开发 Skill

## 适用场景
生命周期模板管理、阶段转换、提交流程、工作流审批、团队模板、状态变更。

## 核心约束

### 规则 1: 生命周期操作使用 LifeCycleHelper
- 提交流程：`LifeCycleHelper.service.promote()`
- 回退流程：`LifeCycleHelper.service.demote()`
- 否决：`LifeCycleHelper.service.deny()`
- 投票：`LifeCycleHelper.service.vote()`

### 规则 2: 生命周期模板命名规范
- 模板通过 `LifeCycleTemplateIdentity` 标识
- 模板名称在系统中全局唯一

### 规则 3: 许可验证
- 生命周期操作前检查用户是否有对应许可
- 角色检查通过 `AccessControlHelper` 或 `WTPrincipal`

---

## 开发模式

### 模式 A: 状态提升/提交

```java
import wt.lifecycle.LifeCycleHelper;
import wt.lifecycle.LifeCycleManaged;
import wt.lifecycle.LifeCycleState;
import wt.fc.WTObject;
import wt.util.WTException;
import wt.org.WTPrincipal;

// 提交到下一阶段
WTObject obj = (WTObject) someObject;
LifeCycleHelper.service.promote(obj, "意见/备注", null);

// 指定路由的目标状态
LifeCycleHelper.service.promote(obj, "意见", "RELEASED", null);

// 批量提交流程
import wt.fc.collections.WTCollection;
LifeCycleHelper.service.promote(wtCollection, "批量提交", null);
```

### 模式 B: 状态回退

```java
import wt.lifecycle.LifeCycleHelper;

// 回退到上一阶段
LifeCycleHelper.service.demote(obj, "退回原因", null);

// 回退到指定阶段
LifeCycleHelper.service.demote(obj, "退回原因", "IN_WORK", null);
```

### 模式 C: 状态查询

```java
import wt.lifecycle.LifeCycleHelper;
import wt.lifecycle.LifeCycleManaged;
import wt.lifecycle.LifeCycleState;

// 获取当前状态
if (obj instanceof LifeCycleManaged) {
    LifeCycleManaged lcm = (LifeCycleManaged) obj;
    LifeCycleState state = lcm.getLifeCycleState();
    String stateName = state.getDisplayName(); // 显示名称
    String stateValue = state.toString();      // 内部值
}

// 判断状态
if ("RELEASED".equals(state.toString())) {
    // 已发布
}

// 检查是否可以提交流程
// 需要先验证用户的权限
```

### 模式 D: 工作流审批

```java
import wt.lifecycle.LifeCycleHelper;
import wt.workflow.WfActivity;
import wt.workflow.WorkflowProcessor;

// 获取工作流活动
// 通过 RouteProcessor 或 WorkflowHelper 处理
```

### 模式 E: 生命周期模板加载

```java
import wt.lifecycle.LifeCycleHelper;
import wt.lifecycle.LifeCycleTemplate;
import wt.lifecycle.LifeCycleTemplateIdentity;

// 按名称获取生命周期模板
// LifeCycleTemplateIdentity identity = LifeCycleTemplateIdentity.newLifeCycleTemplateIdentity("模板名称");
// LifeCycleTemplate template = LifeCycleHelper.service.getLifeCycleTemplate(identity);
```

---

## 关键 API 速查

### 生命周期核心 API

| 类 | 所在包 | 用途 |
|---------|--------|------|
| `LifeCycleHelper` | `wt.lifecycle` | 生命周期操作入口 |
| `LifeCycleManaged` | `wt.lifecycle` | 生命周期管理对象接口 |
| `LifeCycleState` | `wt.lifecycle` | 生命周期状态 |
| `LifeCycleTemplate` | `wt.lifecycle` | 生命周期模板 |
| `LifeCycleTemplateIdentity` | `wt.lifecycle` | 模板标识 |
| `StandardLifeCycleService` | `wt.lifecycle` | 生命周期服务实现 |
| `Gate` | `wt.lifecycle` | 生命周期关卡 |
| `GateWorkflow` | `wt.lifecycle` | 关卡工作流 |

### 生命周期 API 方法

| 方法 | 作用 |
|------|------|
| `promote(obj, comment, routing)` | 提交流程到下一阶段 |
| `promote(obj, comment, state, routing)` | 提交流程到指定状态 |
| `demote(obj, comment, routing)` | 回退到上一阶段 |
| `demote(obj, comment, state, routing)` | 回退到指定状态 |
| `deny(obj, comment, routing)` | 否决 |
| `vote(obj, comment, voteValue, routing)` | 投票 |

### 变更管理核心 API

| 类 | 所在包 | 用途 |
|---------|--------|------|
| `WTChangeOrder2` | `wt.change2` | 变更单 |
| `WTChangeRequest2` | `wt.change2` | 变更请求 |
| `ChangeActivity2` | `wt.change2` | 变更活动 |
| `ChangeService2` | `wt.change2` | 变更服务 |

> 🔍 需要更多 API 详情？调用 MCP 工具 `search_api("LifeCycleHelper")` 或 `lookup_class("wt.lifecycle.LifeCycleHelper")`
> MCP 工具名：`windchill-mcp`

---

## 输出检查清单
- [ ] 生命周期操作使用 `LifeCycleHelper.service` 方法
- [ ] 状态提升/回退的目标状态名称拼写正确（大写，如 "RELEASED"）
- [ ] 操作对象实现了 `LifeCycleManaged` 接口
- [ ] 提交流程前检查了用户权限
- [ ] 使用正确的路由参数（可为 null 让系统自动路由）
- [ ] 生命周期模板名与系统中定义的一致
