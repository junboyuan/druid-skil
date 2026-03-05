# Druid API 参考文档

## 核心 API

### DruidDataSource

Druid 数据源的核心类，提供了连接池管理的主要功能。

#### 创建数据源

```java
// 方式1：使用 Builder
DruidDataSource dataSource = DruidDataSourceBuilder.create()
    .url("jdbc:mysql://localhost:3306/db")
    .username("root")
    .password("password")
    .build();

// 方式2：直接实例化
DruidDataSource dataSource = new DruidDataSource();
dataSource.setUrl("jdbc:mysql://localhost:3306/db");
dataSource.setUsername("root");
dataSource.setPassword("password");
dataSource.setInitialSize(5);
dataSource.setMaxActive(20);

// 方式3：Spring 配置绑定
@ConfigurationProperties(prefix = "spring.datasource.druid")
@Bean
public DataSource dataSource() {
    return new DruidDataSource();
}
```

#### 连接池状态 API

```java
// 连接数统计
int activeCount = dataSource.getActiveCount();      // 活跃连接数
int poolingCount = dataSource.getPoolingCount();    // 空闲连接数
int maxActive = dataSource.getMaxActive();          // 最大连接数
long createCount = dataSource.getCreateCount();     // 累计创建连接数
long destroyCount = dataSource.getDestroyCount();   // 累计销毁连接数

// 等待统计
int waitThreadCount = dataSource.getWaitThreadCount();  // 等待线程数
long activePeak = dataSource.getActivePeak();           // 活跃连接峰值
long poolingPeak = dataSource.getPoolingPeak();         // 空闲连接峰值

// 连接获取时间
long connectTime = dataSource.getConnectTime();          // 连接获取耗时
```

#### 动态配置 API

```java
// 动态调整连接池参数
dataSource.setMaxActive(50);
dataSource.setMinIdle(10);

// 动态添加 Filter
List<Filter> filters = new ArrayList<>();
filters.add(new StatFilter());
filters.add(new WallFilter());
dataSource.setProxyFilters(filters);
```

### Filter API

#### StatFilter

统计监控过滤器，用于收集 SQL 执行统计信息。

```java
StatFilter statFilter = new StatFilter();

// 配置参数
statFilter.setSlowSqlMillis(3000);     // 慢SQL阈值（毫秒）
statFilter.setLogSlowSql(true);        // 记录慢SQL
statFilter.setMergeSql(true);          // 合并相似SQL
statFilter.setDbType("mysql");         // 数据库类型

// 获取统计数据
DruidDataSource dataSource = ...;
List<JdbcSqlStat> stats = dataSource.getDataSourceStat().getSqlStatMap().values().stream()
    .collect(Collectors.toList());

for (JdbcSqlStat stat : stats) {
    String sql = stat.getSql();
    long executeCount = stat.getExecuteCount();
    long totaltime = stat.getTotalTime();
    long maxTimespan = stat.getMaxTimespan();
    long errorCount = stat.getErrorCount();
}
```

#### WallFilter

SQL 防火墙，用于防止 SQL 注入。

```java
WallFilter wallFilter = new WallFilter();
WallConfig config = new WallConfig();

// 安全配置
config.setSelectAllow(true);              // 允许 SELECT
config.setInsertAllow(true);              // 允许 INSERT
config.setUpdateAllow(true);              // 允许 UPDATE
config.setDeleteAllow(true);              // 允许 DELETE
config.setMultiStatementAllow(false);     // 禁止多语句
config.setDeleteWhereNoneCheck(true);      // DELETE 必须有 WHERE
config.setUpdateWhereNoneCheck(true);      // UPDATE 必须有 WHERE

// 配置允许的函数
config.setSelectIntoAllow(false);
config.setReplaceAllow(true);

wallFilter.setConfig(config);

// 检查 SQL 是否合法
WallProvider provider = new WallProvider(config);
WallCheckResult result = provider.check(sql);
if (!result.isSafe()) {
    List<String> violations = result.getViolations();
    // 处理违规 SQL
}
```

#### Log4jFilter / Slf4jLogFilter

日志记录过滤器。

```java
Slf4jLogFilter logFilter = new Slf4jLogFilter();
logFilter.setStatementExecutableSqlLogEnable(true);
logFilter.setStatementLogEnabled(true);
logFilter.setStatementLogErrorEnabled(true);
logFilter.setResultSetLogEnabled(true);
```

### 监控 API

#### JdbcStatManager

统计管理器，用于获取监控数据。

```java
JdbcStatManager statManager = JdbcStatManager.getInstance();

// 获取所有数据源统计
Map<String, Object> stats = statManager.getDataSourceStatMap();

// 获取特定数据源的统计
DruidDataSource dataSource = ...;
JdbcDataSourceStat dataSourceStat = dataSource.getDataSourceStat();

// SQL 统计
Map<String, JdbcSqlStat> sqlStats = dataSourceStat.getSqlStatMap();
for (Map.Entry<String, JdbcSqlStat> entry : sqlStats.entrySet()) {
    JdbcSqlStat sqlStat = entry.getValue();
    System.out.println("SQL: " + sqlStat.getSql());
    System.out.println("执行次数: " + sqlStat.getExecuteCount());
    System.out.println("总耗时: " + sqlStat.getTotalTime() + "ms");
    System.out.println("错误次数: " + sqlStat.getErrorCount());
}

// 连接统计
JdbcConnectionStat connectionStat = dataSourceStat.getConnectionStat();
System.out.println("活跃连接: " + connectionStat.getActiveCount());
System.out.println("连接获取平均时间: " + connectionStat.getConnectMillis());
```

#### DruidStatManagerFacade

提供给外部使用的统计门面。

```java
DruidStatManagerFacade facade = DruidStatManagerFacade.getInstance();

// 获取所有数据源
List<Map<String, Object>> dataSources = facade.getDataSourceList();

// 获取 SQL 统计
List<Map<String, Object>> sqlList = facade.getSqlList();

// 获取 Web 应用统计
List<Map<String, Object>> webAppList = facade.getWebAppList();

// 获取 Spring 监控
List<Map<String, Object>> springList = facade.getSpringList();

// 重置统计
facade.resetAll();
```

### Spring Boot Starter API

#### 配置属性绑定

```java
@Configuration
public class DruidConfig {

    @Bean
    @ConfigurationProperties("spring.datasource.druid")
    public DataSource dataSource() {
        return new DruidDataSource();
    }

    @Bean
    public ServletRegistrationBean<StatViewServlet> druidStatViewServlet() {
        ServletRegistrationBean<StatViewServlet> bean =
            new ServletRegistrationBean<>(new StatViewServlet(), "/druid/*");
        bean.addInitParameter("loginUsername", "admin");
        bean.addInitParameter("loginPassword", "admin");
        bean.addInitParameter("resetEnable", "false");
        return bean;
    }

    @Bean
    public FilterRegistrationBean<WebStatFilter> druidWebStatFilter() {
        FilterRegistrationBean<WebStatFilter> bean =
            new FilterRegistrationBean<>(new WebStatFilter());
        bean.addUrlPatterns("/*");
        bean.addInitParameter("exclusions", "*.js,*.gif,*.jpg,*.png,*.css,*.ico,/druid/*");
        return bean;
    }
}
```

#### 监控端点

```java
// Actuator 端点
@RestController
@RequestMapping("/actuator/druid")
public class DruidEndpoint {

    @Autowired
    private DataSource dataSource;

    @GetMapping("/datasource")
    public Map<String, Object> dataSourceStat() {
        DruidDataSource druidDataSource = (DruidDataSource) dataSource;
        Map<String, Object> result = new HashMap<>();
        result.put("activeCount", druidDataSource.getActiveCount());
        result.put("poolingCount", druidDataSource.getPoolingCount());
        result.put("maxActive", druidDataSource.getMaxActive());
        return result;
    }

    @GetMapping("/sql")
    public List<Map<String, Object>> sqlStats() {
        DruidDataSource druidDataSource = (DruidDataSource) dataSource;
        return DruidStatManagerFacade.getInstance()
            .getSqlStatData(druidDataSource);
    }
}
```

### 事务 API

```java
// 编程式事务
DruidDataSource dataSource = ...;
Connection conn = dataSource.getConnection();
try {
    conn.setAutoCommit(false);
    // 执行 SQL
    conn.commit();
} catch (Exception e) {
    conn.rollback();
} finally {
    conn.close();
}

// Spring 事务
@Transactional
public void save(User user) {
    userRepository.save(user);
}
```

## 工具类

### SQL 格式化

```java
// SQL 格式化工具
String formattedSql = SQLUtils.format(sql, JdbcConstants.MYSQL);

// SQL 解析
SQLStatementParser parser = SQLParserUtils.createSQLStatementParser(sql, JdbcConstants.MYSQL);
SQLStatement statement = parser.parseStatement();

// SQL 验证
List<SQLStatement> statements = SQLUtils.parseStatements(sql, JdbcConstants.MYSQL);
```

### 数据库类型判断

```java
// 判断数据库类型
String dbType = JdbcUtils.getDbType(jdbcUrl, null);
boolean isMySQL = JdbcUtils.isMySql(jdbcUrl);
boolean isOracle = JdbcUtils.isOracle(jdbcUrl);
boolean isPostgreSQL = JdbcUtils.isPostgreSQL(jdbcUrl);
```