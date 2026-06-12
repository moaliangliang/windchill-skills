# wc-query: Windchill 查询与报表开发 Skill

## 适用场景
高级搜索、WTPartQuery、QuerySpec 构建、SQL 查询、搜索条件构造、报表数据导出。

## 核心约束

### 规则 1: 查询类和接口在 wt.query 包
- `QuerySpec` — 最常用的查询构建类
- `SearchCondition` — 搜索条件
- `QueryException` — 查询异常处理
- 查询结果使用 `wt.fc.QueryResult` 遍历

### 规则 2: 复杂查询使用 QuerySpec
- 多表关联使用 `addJoin` 或 `appendSearchCondition`
- 排序使用 `appendOrderBy`
- 分页使用 `PagingQueryResult`

### 规则 3: 搜索服务优先使用 SearchService
- `WindchillSearchService` 提供高级搜索功能
- `AttributeRangeSearch`、`StringSearch` 等用于属性范围搜索

### 规则 4: 查询结果遍历
- 始终使用 `while (qr.hasMoreElements())` 模式
- 结果元素需要根据查询类型做类型转换

---

## 开发模式

### 模式 A: QuerySpec 基础查询

```java
import wt.fc.QueryResult;
import wt.fc.PersistenceHelper;
import wt.query.QuerySpec;
import wt.query.SearchCondition;
import wt.part.WTPart;

// 按类型和条件查询
QuerySpec qs = new QuerySpec(WTPart.class);

// 添加条件
SearchCondition sc1 = new SearchCondition(WTPart.class,
    WTPart.NUMBER, SearchCondition.EQUAL, "目标编号");
qs.appendSearchCondition(sc1);

// 排序
qs.appendOrderBy(new SearchCondition(WTPart.class, WTPart.NAME, SearchCondition.EQUAL, ""));
qs.setAscending(true);

// 执行查询
QueryResult qr = PersistenceHelper.manager.find(qs);
while (qr.hasMoreElements()) {
    WTPart part = (WTPart) qr.nextElement();
    // 处理结果
}
```

### 模式 B: 多表关联查询

```java
import wt.fc.QueryResult;
import wt.fc.PersistenceHelper;
import wt.query.QuerySpec;
import wt.query.SearchCondition;
import wt.part.WTPart;
import wt.part.WTPartMaster;

// 部件 + 主数据关联查询
QuerySpec qs = new QuerySpec();
int partIdx = qs.appendClassList(WTPart.class, true);
int masterIdx = qs.appendClassList(WTPartMaster.class, false);

// 关联条件
SearchCondition join = new SearchCondition(WTPart.class,
    "masterReference.key.id", "=",
    WTPartMaster.class, "thePersistInfo.theObjectIdentifier.id");
qs.appendWhere(join);

// 业务条件
qs.appendWhere(new SearchCondition(WTPart.class,
    WTPart.NUMBER, SearchCondition.LIKE, "%关键字%"));

QueryResult qr = PersistenceHelper.manager.find(qs);
while (qr.hasMoreElements()) {
    Object[] row = (Object[]) qr.nextElement();
    WTPart part = (WTPart) row[partIdx];
    WTPartMaster master = (WTPartMaster) row[masterIdx];
}
```

### 模式 C: 搜索条件类型

```java
// 精确匹配
new SearchCondition(WTPart.class, "number", "=", "ABC-001");

// 模糊匹配
new SearchCondition(WTPart.class, "name", SearchCondition.LIKE, "%关键字%");

// 范围匹配
new SearchCondition(WTPart.class, "modifyStamp", ">=", someTimestamp);

// IN 条件
new SearchCondition(WTPart.class, "state", SearchCondition.IN, stateArray);

// IS NULL
SearchCondition.createIsNullCondition(WTPart.class, "description");

// IS NOT NULL
SearchCondition.createIsNotNullCondition(WTPart.class, "description");

// 组合条件（AND）
SearchCondition sc1 = new SearchCondition(...);
SearchCondition sc2 = new SearchCondition(...);
sc1.setAndOperator();
qs.appendSearchCondition(sc1);
qs.appendSearchCondition(sc2);

// 组合条件（OR）
sc1.setOrOperator();
```

### 模式 D: 使用 Service 的查询方法

```java
// 部分自带便捷查询方法
import wt.part.WTPartHelper;

WTPartHelper.service.getUsesWTPartsWithOccurrences(part, configSpec);
WTPartHelper.service.getUsesWTParts(part, configSpec);
```

---

## 关键 API 速查

### 查询核心类

| 类 | 所在包 | 用途 |
|---------|--------|------|
| `QuerySpec` | `wt.query` | 查询规范构建 |
| `SearchCondition` | `wt.query` | 搜索条件 |
| `QueryResult` | `wt.fc` | 查询结果集 |
| `PagingQueryResult` | `wt.fc` | 分页查询结果 |
| `WindchillSearchService` | `wt.query` | 高级搜索服务 |

### 查询操作符

| 常量 | 值 | 用途 |
|------|------|--------|
| `SearchCondition.EQUAL` | "=" | 等于 |
| `SearchCondition.NOT_EQUAL` | "<>" | 不等于 |
| `SearchCondition.LIKE` | "LIKE" | 模糊匹配 |
| `SearchCondition.GREATER_THAN` | ">" | 大于 |
| `SearchCondition.LESS_THAN` | "<" | 小于 |
| `SearchCondition.IN` | "IN" | 集合包含 |

> 🔍 需要更多 API 详情？调用 MCP 工具 `search_api("QuerySpec")` 或 `lookup_class("wt.query.QuerySpec")`
> MCP 工具名：`windchill-mcp`

---

## 输出检查清单
- [ ] 查询路径正确（单表/多表，join 条件完整）
- [ ] QuerySpec 的 classList 和 where 条件对应正确
- [ ] 多表查询结果使用 `Object[]` 而非单个对象
- [ ] 搜索条件使用 SearchCondition 常量而非硬编码字符串
- [ ] 查询结果遍历使用 `while(hasMoreElements)` + 类型转换
- [ ] ConfigSpec 在需要版本控制时已使用
