# wc-mvc: Windchill MVC 与前端开发 Skill

## 适用场景
InfoPage 页签扩展、表单处理、JSP 页面、特性配置、MVC 框架、REST API、客户端服务端交互。

## 核心约束

### 规则 1: Windchill MVC 遵循特定框架
- 使用 PTC 的 MVC 框架（非 Spring MVC）
- Controller 继承特定基类
- 表单提交使用 `ActionForm` / `DynamicActionForm`
- 前端 JSP 使用 Windchill 标签库

### 规则 2: 客户端-服务端通信
- 客户端（JSP）通过 URL 调用服务端 Processor
- Processor 必须实现 `wt.method.RemoteAccess` 接口
- 参数通过 URL query string 传递

### 规则 3: REST API
- Windchill 支持 RESTful WebService
- 使用 `wt.method.RemoteMethodServer` 进行远程方法调用
- 外部系统集成使用标准 REST 接口

---

## 开发模式

### 模式 A: Processor（服务端处理入口）

```java
import wt.method.RemoteAccess;
import wt.method.RemoteMethodServer;
import wt.util.WTException;

public class MyProcessor implements RemoteAccess {

    public void process(String oid, String param1) throws WTException {
        // 业务逻辑
        // 被 JSP 或 URL 调用
    }

    public String getData(String oid) throws WTException {
        // 返回数据给前端
        return "someData";
    }
}
```

### 模式 B: JSP 页面

```jsp
<%-- 使用 Windchill 标签库 --%>
<%@ taglib uri="http://www.ptc.com/windchill/taglib/mvc" prefix="mvc" %>
<%@ include file="/netmarkets/jsp/util/begin.jspf" %>

<%-- 表单 --%>
<form method="post" action="<%= processorUrl %>">
    <input type="hidden" name="oid" value="<%= oid %>">
    <label>参数:</label>
    <input type="text" name="param1">
    <input type="submit" value="提交">
</form>

<%@ include file="/netmarkets/jsp/util/end.jspf" %>
```

### 模式 C: InfoPage 页签扩展

```xml
<!-- 注册 InfoPage 页签 -->
<!-- 在 xxx-actions.xml 中配置 -->
<objecttype name="wt.part.WTPart">
    <infopage>
        <tab name="customTab"
             label="自定义页签"
             url="/netmarkets/jsp/custom/mytab.jsp"/>
        <service name="customService"
                 class="com.yourco.CustomService"/>
    </infopage>
</objecttype>
```

### 模式 D: 资源文件（国际化）

```java
import wt.util.resource.WTListResourceBundle;
import wt.util.resource.WTEntry;

public class MyResource extends WTListResourceBundle {

    @WTEntry(description = "Label")
    public static final String MY_LABEL = "my.label";

    static {
        put(MY_LABEL, "My Label");
    }
}
```

```java
// 中文资源文件: MyResource_zh_CN.java
import wt.util.resource.WTListResourceBundle;
import wt.util.resource.WTEntry;

public class MyResource_zh_CN extends WTListResourceBundle {

    @WTEntry(description = "标签")
    public static final String MY_LABEL = "my.label";

    static {
        put(MY_LABEL, "我的标签");
    }
}
```

### 模式 E: 远程方法调用

```java
import wt.method.RemoteMethodServer;
import wt.method.RemoteAccess;

// 服务器端调用另一个 Processor
RemoteMethodServer rms = RemoteMethodServer.getDefault();
String result = (String) rms.invoke("process", MyProcessor.class.getName(),
    null, new Class[]{String.class}, new Object[]{"param"});
```

---

## 关键 API 速查

### MVC/前端核心 API

| 类/接口 | 所在包 | 用途 |
|---------|--------|------|
| `RemoteAccess` | `wt.method` | Processor 标记接口 |
| `RemoteMethodServer` | `wt.method` | 远程方法调用 |
| `WTListResourceBundle` | `wt.util.resource` | 资源文件基类 |
| `WTEntry` | `wt.util.resource` | 资源条目注解 |

### 常用 JSP 标签库

| URI | 前缀 | 用途 |
|-----|------|------|
| `http://www.ptc.com/windchill/taglib/mvc` | `mvc` | MVC 标签 |
| `http://www.ptc.com/windchill/taglib/core` | `wc` | 核心标签 |
| `http://www.ptc.com/windchill/taglib/uitree` | `tree` | 树形控件 |

### 常用 JSP include

| 文件 | 用途 |
|------|------|
| `/netmarkets/jsp/util/begin.jspf` | 页面开始（含 DOCTYPE、head） |
| `/netmarkets/jsp/util/end.jspf` | 页面结束 |
| `/netmarkets/jsp/util/begin_basic.jspf` | 简化版开始 |

---

## 公司代码库参考
> 🔍 查找公司已有 MVC/前端实现：调用 MCP 工具 `search_codebase("*.jsp")` 或 `search_codebase("RemoteAccess")`
> MCP 工具名：`windchill-mcp`

---

## 输出检查清单
- [ ] Processor 实现了 `RemoteAccess` 接口
- [ ] JSP 页面引用了正确的标签库和 begin/end include
- [ ] 资源文件继承了 `WTListResourceBundle`，key 使用全小写点分隔
- [ ] 中文字符串放在 `*_zh_CN.java` 资源文件中
- [ ] InfoPage 页签 XML 配置的 URL 路径正确
- [ ] 表单提交的 action URL 指向正确的 Processor
