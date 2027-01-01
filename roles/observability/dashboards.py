#!/usr/bin/env python3
import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parent / "files" / "grafana" / "dashboards"
VM = {"type": "victoriametrics-metrics-datasource", "uid": "victoriametrics"}
VL = {"type": "victoriametrics-logs-datasource", "uid": "victorialogs"}
TAG = "xetera"
D = r"\\."
RI = "$__rate_interval"
N = 'instance="$node"'
ERR_LEVEL = 'level:~"(?i)^(err|error|crit|critical|alert|emerg|fatal)$"'
ERR_MSG = '~"(?i)(error|fatal|panic|exception|traceback)"'


def lr(expr, label, regex, src="chart"):
    return f'label_replace({expr}, "{label}", "$1", "{src}", "{regex}")'


def rate(expr):
    return f"rate({expr}[{RI}])"


def q(expr, legend="", instant=False, table=False, ds=VM):
    t = {"datasource": ds, "expr": expr, "legendFormat": legend, "editorMode": "code"}
    if instant:
        t["instant"] = True
        t["range"] = False
    if table:
        t["format"] = "table"
    return t


def vl(expr, query_type="instant", fields=None, legend="", max_lines=None):
    t = {"datasource": VL, "expr": expr, "queryType": query_type, "legendFormat": legend}
    if fields:
        t["fields"] = fields
        t["fieldsLimit"] = 15
    if max_lines:
        t["maxLines"] = max_lines
    return t


def refs(targets):
    for i, t in enumerate(targets):
        t["refId"] = chr(ord("A") + i)
    return targets


def thresholds(*steps):
    out = [{"color": steps[0], "value": None}]
    for value, color in steps[1:]:
        out.append({"color": color, "value": value})
    return {"mode": "absolute", "steps": out}


def mapping(values):
    return [{"type": "value", "options": {str(k): {"text": v[0], "color": v[1], "index": i} for i, (k, v) in enumerate(values.items())}}]


def override(name, props, matcher="byName"):
    return {"matcher": {"id": matcher, "options": name}, "properties": [{"id": k, "value": v} for k, v in props.items()]}


def ts(title, targets, unit=None, stack=False, fill=10, min=None, max=None, decimals=None, legend="list", calcs=None, overrides=None, thresholds_=None, bars=False, desc=None):
    defaults = {
        "unit": unit,
        "custom": {
            "drawStyle": "bars" if bars else "line",
            "lineWidth": 1,
            "fillOpacity": fill,
            "showPoints": "never",
            "spanNulls": False,
            "stacking": {"mode": "normal" if stack else "none", "group": "A"},
            "thresholdsStyle": {"mode": "line" if thresholds_ else "off"},
        },
    }
    if min is not None:
        defaults["min"] = min
    if max is not None:
        defaults["max"] = max
    if decimals is not None:
        defaults["decimals"] = decimals
    if thresholds_:
        defaults["thresholds"] = thresholds_
    return {
        "type": "timeseries",
        "title": title,
        "description": desc,
        "datasource": targets[0]["datasource"],
        "targets": refs(targets),
        "fieldConfig": {"defaults": defaults, "overrides": overrides or []},
        "options": {
            "legend": {"displayMode": legend, "placement": "bottom", "showLegend": True, "calcs": calcs or []},
            "tooltip": {"mode": "multi", "sort": "desc"},
        },
    }


def stat(title, targets, unit=None, thresholds_=None, mappings=None, decimals=None, color_mode="value", graph="none", desc=None, text_mode="auto"):
    defaults = {"unit": unit, "thresholds": thresholds_ or thresholds("green")}
    if mappings:
        defaults["mappings"] = mappings
    if decimals is not None:
        defaults["decimals"] = decimals
    return {
        "type": "stat",
        "title": title,
        "description": desc,
        "datasource": targets[0]["datasource"],
        "targets": refs(targets),
        "fieldConfig": {"defaults": defaults, "overrides": []},
        "options": {
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "colorMode": color_mode,
            "graphMode": graph,
            "textMode": text_mode,
            "justifyMode": "auto",
            "orientation": "auto",
            "wideLayout": True,
        },
    }


def gauge(title, targets, unit="percent", min=0, max=100, thresholds_=None, desc=None):
    return {
        "type": "gauge",
        "title": title,
        "description": desc,
        "datasource": targets[0]["datasource"],
        "targets": refs(targets),
        "fieldConfig": {"defaults": {"unit": unit, "min": min, "max": max, "thresholds": thresholds_ or thresholds("green", (70, "yellow"), (90, "red"))}, "overrides": []},
        "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "showThresholdLabels": False, "showThresholdMarkers": True},
    }


def bargauge(title, targets, unit=None, max=None, thresholds_=None, desc=None, display="gradient"):
    defaults = {"unit": unit, "thresholds": thresholds_ or thresholds("blue")}
    if max is not None:
        defaults["max"] = max
        defaults["min"] = 0
    return {
        "type": "bargauge",
        "title": title,
        "description": desc,
        "datasource": targets[0]["datasource"],
        "targets": refs(targets),
        "fieldConfig": {"defaults": defaults, "overrides": []},
        "options": {
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "orientation": "horizontal",
            "displayMode": display,
            "showUnfilled": True,
            "valueMode": "color",
            "namePlacement": "left",
            "sizing": "auto",
        },
    }


def table(title, targets, transformations=None, overrides=None, sort=None, desc=None):
    opts = {"showHeader": True, "cellHeight": "sm", "footer": {"show": False}}
    if sort:
        opts["sortBy"] = [{"displayName": sort[0], "desc": sort[1]}]
    return {
        "type": "table",
        "title": title,
        "description": desc,
        "datasource": targets[0]["datasource"],
        "targets": refs(targets),
        "transformations": transformations or [],
        "fieldConfig": {"defaults": {"custom": {"align": "auto", "cellOptions": {"type": "auto"}}}, "overrides": overrides or []},
        "options": opts,
    }


def logs(title, expr, max_lines=500, desc=None):
    return {
        "type": "logs",
        "title": title,
        "description": desc,
        "datasource": VL,
        "targets": refs([vl(expr, "instant", max_lines=max_lines)]),
        "options": {
            "showTime": True,
            "showLabels": False,
            "showCommonLabels": False,
            "wrapLogMessage": True,
            "prettifyLogMessage": False,
            "enableLogDetails": True,
            "dedupStrategy": "none",
            "sortOrder": "Descending",
        },
    }


def hits(title, expr, field, desc=None):
    return ts(title, [vl(expr, "hits", fields=[field], legend=f"{{{{{field}}}}}")], unit="short", stack=True, bars=True, fill=80, desc=desc)


def organize(exclude=(), rename=None, order=None):
    t = {"id": "organize", "options": {"excludeByName": {k: True for k in exclude}, "renameByName": rename or {}}}
    if order:
        t["options"]["indexByName"] = {name: i for i, name in enumerate(order)}
    return t


STATE_TABLE_EXCLUDE = ("Time", "Value", "__name__", "chart", "family", "instance", "job")


def state_table(title, metric_expr, label, regex, label_title, state_colors, extra_exclude=(), desc=None):
    expr = lr(f"{metric_expr} == 1", label, regex)
    colors = {k: (k, v) for k, v in state_colors.items()}
    return table(
        title,
        [q(expr, instant=True, table=True)],
        [organize(STATE_TABLE_EXCLUDE + extra_exclude, {label: label_title, "dimension": "state"}, [label, "dimension"])],
        [override("state", {"mappings": mapping(colors), "custom.cellOptions": {"type": "color-background"}})],
        sort=("state", False),
        desc=desc,
    )


class Grid:
    def __init__(self):
        self.x = 0
        self.y = 0
        self.rowh = 0
        self.panels = []

    def add(self, panel, w=12, h=8):
        if self.x + w > 24:
            self.newline()
        panel["gridPos"] = {"x": self.x, "y": self.y, "w": w, "h": h}
        self.x += w
        self.rowh = max(self.rowh, h)
        self.panels.append(panel)
        return self

    def newline(self):
        if self.x:
            self.x = 0
            self.y += self.rowh
            self.rowh = 0

    def row(self, title):
        self.newline()
        self.panels.append({"type": "row", "title": title, "collapsed": False, "gridPos": {"x": 0, "y": self.y, "w": 24, "h": 1}, "panels": []})
        self.y += 1
        return self


def var_query(name, query, label=None, multi=False, include_all=False, regex="", default=None, ds=VM):
    v = {
        "name": name,
        "label": label or name,
        "type": "query",
        "datasource": ds,
        "definition": query,
        "query": {"query": query, "refId": f"var-{name}"},
        "refresh": 2,
        "sort": 1,
        "multi": multi,
        "includeAll": include_all,
        "regex": regex,
        "hide": 0,
        "options": [],
        "current": {},
    }
    if include_all:
        v["allValue"] = ".*"
    if default:
        v["current"] = {"text": default, "value": default, "selected": True}
    return v


def var_custom(name, values, label=None, multi=True, include_all=True):
    return {
        "name": name,
        "label": label or name,
        "type": "custom",
        "query": ",".join(values),
        "multi": multi,
        "includeAll": include_all,
        "allValue": ".*",
        "options": [{"text": "All", "value": "$__all", "selected": True}] + [{"text": v, "value": v, "selected": False} for v in values],
        "current": {"text": "All", "value": "$__all", "selected": True},
        "hide": 0,
    }


def var_text(name, label=None, default=""):
    return {"name": name, "label": label or name, "type": "textbox", "query": default, "current": {"text": default, "value": default}, "options": [], "hide": 0}


def dashboard(uid, title, grid, variables=None, refresh="30s", time_from="now-6h", description=""):
    for i, p in enumerate(grid.panels, 1):
        p["id"] = i
    return {
        "id": None,
        "uid": uid,
        "title": title,
        "description": description,
        "tags": [TAG],
        "timezone": "browser",
        "schemaVersion": 39,
        "version": 1,
        "editable": False,
        "graphTooltip": 1,
        "refresh": refresh,
        "time": {"from": time_from, "to": "now"},
        "timepicker": {},
        "templating": {"list": variables or []},
        "annotations": {"list": []},
        "links": [{"type": "dashboards", "tags": [TAG], "asDropdown": True, "title": "Dashboards", "includeVars": False, "keepTime": True, "icon": "external link"}],
        "panels": grid.panels,
    }


NODE_VAR = var_query("node", "label_values(netdata_system_uptime_seconds_average, instance)", "Host")

UNIT_STATE_METRIC = '{__name__=~"netdata_systemd_.*_unit_state_state_average"'


def systemd_units_table(node_filter):
    expr = lr(f"{UNIT_STATE_METRIC}, {node_filter}}} == 1", "unit", "systemdunits_local" + D + "systemd_(?:service|mount|automount|socket|timer|target)_unit_state_(.*)")
    expr = lr(expr, "type", "systemdunits_local" + D + "systemd_([a-z]+)_unit_state_.*")
    return table(
        "systemd units",
        [q(expr, instant=True, table=True)],
        [organize(STATE_TABLE_EXCLUDE, {"dimension": "state"}, ["unit", "type", "dimension"])],
        [override("state", {"mappings": mapping({"active": ("active", "green"), "activating": ("activating", "blue"), "deactivating": ("deactivating", "yellow"), "inactive": ("inactive", "yellow"), "failed": ("failed", "red")}), "custom.cellOptions": {"type": "color-background"}})],
        sort=("state", False),
    )


def container_health_table(node_filter):
    return state_table(
        "Container health",
        f"netdata_docker_container_health_status_status_average{{{node_filter}}}",
        "container",
        "docker_local" + D + "docker_container_health_status_(.*)",
        "container",
        {"healthy": "green", "starting": "blue", "no_healthcheck": "yellow", "unhealthy": "red", "not_running_unhealthy": "red"},
    )


def host_cpu_pct(by="instance", flt=""):
    return f"100 - avg by ({by})(netdata_system_cpu_percentage_average{{dimension=\"idle\"{flt}}})"


def host_mem_pct(by="instance", flt=""):
    return f"100 * sum by ({by})(netdata_system_ram_MiB_average{{dimension=\"used\"{flt}}}) / sum by ({by})(netdata_system_ram_MiB_average{{{flt.lstrip(', ')}}})"


def fs_pct(flt, by="instance, family"):
    return f"100 * sum by ({by})(netdata_disk_space_GiB_average{{dimension=\"used\"{flt}}}) / sum by ({by})(netdata_disk_space_GiB_average{{{flt.lstrip(', ')}}})"


PCT_THRESHOLDS = thresholds("green", (70, "yellow"), (90, "red"))
ZERO_RED = thresholds("green", (1, "red"))
ZERO_YELLOW = thresholds("green", (1, "yellow"))
OK_MAP = mapping({"1": ("OK", "green"), "0": ("FAIL", "red")})
UP_MAP = mapping({"1": ("UP", "green"), "0": ("DOWN", "red")})


def overview():
    g = Grid()
    g.row("Fleet")
    g.add(stat("Hosts reporting", [q("count(count by (instance)(netdata_system_uptime_seconds_average))")], thresholds_=thresholds("red", (3, "green"))), 3, 4)
    g.add(stat("Active alerts", [q('sum(alertmanager_alerts{state="active"})')], thresholds_=ZERO_RED, desc="Alerts currently active in Alertmanager, from Netdata and vmalert"), 3, 4)
    g.add(stat("Unhealthy containers", [q('count(netdata_docker_container_health_status_status_average{dimension=~"unhealthy|not_running_unhealthy"} == 1) or vector(0)')], thresholds_=ZERO_RED), 3, 4)
    g.add(stat("Containers without healthcheck", [q('count(netdata_docker_container_health_status_status_average{dimension="no_healthcheck"} == 1) or vector(0)')], thresholds_=ZERO_YELLOW), 3, 4)
    g.add(stat("Failed HTTP checks", [q('count(netdata_httpcheck_status_boolean_average{dimension="success"} == 0) or vector(0)')], thresholds_=ZERO_RED), 3, 4)
    g.add(stat("Scrape targets down", [q("count(up == 0) or vector(0)")], thresholds_=ZERO_RED), 3, 4)
    g.add(stat("Failed systemd units", [q(f'count({UNIT_STATE_METRIC}, dimension="failed"}} == 1) or vector(0)')], thresholds_=ZERO_RED), 3, 4)
    g.add(stat("Hosts needing reboot", [q('count(netdata_system_post_update_reboot_status_status_average{dimension="required"} == 1) or vector(0)')], thresholds_=ZERO_YELLOW), 3, 4)

    g.row("Hosts")
    g.add(
        table(
            "Host summary",
            [
                q("max by (instance)(netdata_system_uptime_seconds_average)", instant=True, table=True),
                q(host_cpu_pct(), instant=True, table=True),
                q(host_mem_pct(), instant=True, table=True),
                q('max by (instance)(netdata_system_load_load_average{dimension="load1"})', instant=True, table=True),
                q(fs_pct(', chart="disk_space./"', by="instance"), instant=True, table=True),
                q("max by (instance)(netdata_ip_tcpsock_active_connections_average)", instant=True, table=True),
                q("max by (instance)(netdata_anomaly_detection_anomaly_rate_percentage_average)", instant=True, table=True),
                q("max by (instance)(lag(netdata_system_uptime_seconds_average[30m]))", instant=True, table=True),
            ],
            [
                {"id": "merge", "options": {}},
                organize(
                    ("Time",),
                    {"instance": "host", "Value #A": "uptime", "Value #B": "cpu %", "Value #C": "memory %", "Value #D": "load 1m", "Value #E": "root fs %", "Value #F": "tcp connections", "Value #G": "anomaly rate %", "Value #H": "netdata lag"},
                ),
            ],
            [
                override("uptime", {"unit": "dtdurations", "decimals": 0}),
                override("cpu %", {"unit": "percent", "decimals": 1, "thresholds": PCT_THRESHOLDS, "custom.cellOptions": {"type": "gauge", "mode": "basic"}, "min": 0, "max": 100}),
                override("memory %", {"unit": "percent", "decimals": 1, "thresholds": PCT_THRESHOLDS, "custom.cellOptions": {"type": "gauge", "mode": "basic"}, "min": 0, "max": 100}),
                override("root fs %", {"unit": "percent", "decimals": 1, "thresholds": PCT_THRESHOLDS, "custom.cellOptions": {"type": "gauge", "mode": "basic"}, "min": 0, "max": 100}),
                override("load 1m", {"decimals": 2}),
                override("anomaly rate %", {"unit": "percent", "decimals": 2}),
                override("netdata lag", {"unit": "s", "decimals": 0, "thresholds": thresholds("green", (120, "red")), "custom.cellOptions": {"type": "color-text"}}),
            ],
            sort=("host", False),
        ),
        24,
        6,
    )

    g.row("Trends")
    g.add(ts("CPU usage", [q(host_cpu_pct(), "{{instance}}")], "percent", min=0, max=100))
    g.add(ts("Memory used", [q(host_mem_pct(), "{{instance}}")], "percent", min=0, max=100))
    g.add(ts("Load (1m)", [q('netdata_system_load_load_average{dimension="load1"}', "{{instance}}")], "short", min=0))
    g.add(ts("Running + blocked processes", [q('sum by (instance)(netdata_system_processes_processes_average)', "{{instance}}")], "short", min=0))
    g.add(ts("Network", [q('sum by (instance)(netdata_system_net_kilobits_persec_average{dimension="received"})', "{{instance}} in"), q('-sum by (instance)(netdata_system_net_kilobits_persec_average{dimension="sent"})', "{{instance}} out")], "Kbits", desc="Physical interfaces only. Outbound is drawn negative."))
    g.add(ts("Disk I/O", [q('sum by (instance)(netdata_system_io_KiB_persec_average{dimension="reads"})', "{{instance}} read"), q('-sum by (instance)(netdata_system_io_KiB_persec_average{dimension="writes"})', "{{instance}} write")], "KiBs", desc="Writes are drawn negative."))
    g.add(ts("CPU pressure (some, 10s)", [q('netdata_system_cpu_some_pressure_percentage_average{dimension="some 10"}', "{{instance}}")], "percent", min=0))
    g.add(ts("Memory pressure (some, 10s)", [q('netdata_system_memory_some_pressure_percentage_average{dimension="some 10"}', "{{instance}}")], "percent", min=0))
    g.add(ts("I/O pressure (some, 10s)", [q('netdata_system_io_some_pressure_percentage_average{dimension="some 10"}', "{{instance}}")], "percent", min=0))
    g.add(ts("Root filesystem used", [q(fs_pct(', chart="disk_space./"', by="instance"), "{{instance}}")], "percent", min=0, max=100))
    g.add(ts("TCP connections", [q("netdata_ip_tcpsock_active_connections_average", "{{instance}}")], "short", min=0))
    g.add(ts("Anomaly rate", [q("max by (instance)(netdata_anomaly_detection_anomaly_rate_percentage_average)", "{{instance}}")], "percent", min=0))

    g.row("Logs")
    g.add(hits("Log volume by host", "*", "node"))
    g.add(hits("Error logs by host", f"{ERR_LEVEL} OR {ERR_MSG}", "node"))
    g.add(logs("Recent errors", f"{ERR_LEVEL} OR {ERR_MSG}", 200), 24, 12)
    return dashboard("overview", "Overview", g, description="Fleet-wide health across neoxetflix, xetorage and plex-proxy")


def host():
    g = Grid()
    f = f"{{{N}}}"
    g.row("Overview")
    g.add(stat("Uptime", [q(f"netdata_system_uptime_seconds_average{f}")], "dtdurations", decimals=0), 3, 4)
    g.add(stat("CPU", [q(host_cpu_pct(flt=f", {N}"))], "percent", PCT_THRESHOLDS, decimals=1, graph="area"), 3, 4)
    g.add(stat("Memory used", [q(host_mem_pct(flt=f", {N}"))], "percent", PCT_THRESHOLDS, decimals=1, graph="area"), 3, 4)
    g.add(stat("Root filesystem", [q(fs_pct(f', chart="disk_space./", {N}', by="instance"))], "percent", PCT_THRESHOLDS, decimals=1), 3, 4)
    g.add(stat("Load 1m / 5m / 15m", [q(f"netdata_system_load_load_average{f}", "{{dimension}}")], "short", decimals=2, text_mode="value_and_name"), 4, 4)
    g.add(stat("Processes", [q(f"netdata_system_active_processes_processes_average{f}")], "short"), 2, 4)
    g.add(stat("TCP connections", [q(f"netdata_ip_tcpsock_active_connections_average{f}")], "short"), 2, 4)
    g.add(stat("Clock offset", [q(f"netdata_system_clock_sync_offset_milliseconds_average{f}")], "ms", thresholds("green", (100, "yellow"), (1000, "red")), decimals=1), 2, 4)
    g.add(stat("Reboot required", [q(f'netdata_system_post_update_reboot_status_status_average{{{N}, dimension="required"}}')], mappings=mapping({"0": ("no", "green"), "1": ("yes", "yellow")}), thresholds_=ZERO_YELLOW), 2, 4)

    g.row("CPU")
    g.add(ts("CPU usage", [q(f'netdata_system_cpu_percentage_average{{{N}, dimension!="idle"}}', "{{dimension}}")], "percent", stack=True, min=0, max=100))
    g.add(ts("Load", [q(f"netdata_system_load_load_average{f}", "{{dimension}}")], "short", min=0))
    g.add(ts("CPU pressure (some)", [q(f"netdata_system_cpu_some_pressure_percentage_average{f}", "{{dimension}}")], "percent", min=0), 8)
    g.add(ts("Context switches and forks", [q(f"netdata_system_ctxt_context_switches_persec_average{f}", "context switches"), q(f"netdata_system_forks_processes_persec_average{f}", "forks")], "ops", min=0), 8)
    g.add(ts("Interrupts and softirqs", [q(f"netdata_system_intr_interrupts_persec_average{f}", "interrupts"), q(f"sum(netdata_system_softirqs_softirqs_persec_average{f})", "softirqs")], "ops", min=0), 8)
    g.add(ts("CPU frequency", [q(f"avg(netdata_cpufreq_cpufreq_MHz_average{f})", "avg"), q(f"max(netdata_cpufreq_cpufreq_MHz_average{f})", "max")], "MHz", min=0), 8)
    g.add(ts("Package power", [q(f"netdata_cpu_powercap_intel_rapl_zone_Watts_average{f}", "package"), q(f"netdata_cpu_powercap_intel_rapl_subzones_Watts_average{f}", "{{dimension}}")], "watt", min=0), 8)
    g.add(ts("Core throttling events", [q(f"sum(netdata_cpu_core_throttling_events_persec_average{f})", "throttling")], "ops", min=0), 8)
    g.add(ts("Temperatures", [q(lr(f"netdata_system_hw_sensor_temperature_input_degrees_Celsius_average{f}", "sensor", "sensors" + D + "temperature_(.*)_input"), "{{sensor}}")], "celsius"), 16)
    g.add(ts("Idle jitter", [q(f"netdata_system_idlejitter_microseconds_lost_persec_average{f}", "{{dimension}}")], "µs", min=0), 8)

    g.row("Memory")
    g.add(ts("RAM", [q(f"netdata_system_ram_MiB_average{f}", "{{dimension}}")], "mbytes", stack=True, min=0))
    g.add(ts("Available and committed", [q(f"netdata_mem_available_MiB_average{f}", "available"), q(f"netdata_mem_committed_MiB_average{f}", "committed")], "mbytes", min=0))
    g.add(ts("Swap", [q(f"netdata_mem_swap_MiB_average{f}", "{{dimension}}")], "mbytes", stack=True, min=0), 8)
    g.add(ts("Swap I/O", [q(f"netdata_mem_swapio_KiB_persec_average{f}", "{{dimension}}")], "KiBs", min=0), 8)
    g.add(ts("Memory pressure (some)", [q(f"netdata_system_memory_some_pressure_percentage_average{f}", "{{dimension}}")], "percent", min=0), 8)
    g.add(ts("Kernel memory", [q(f"netdata_mem_kernel_MiB_average{f}", "{{dimension}}")], "mbytes", stack=True, min=0), 8)
    g.add(ts("Page faults", [q(f"netdata_mem_pgfaults_faults_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(ts("OOM kills", [q(f"netdata_mem_oom_kill_kills_persec_average{f}", "kills")], "ops", min=0, bars=True, fill=80), 8)
    g.add(ts("Page cache hit ratio", [q(f"netdata_mem_cachestat_ratio_percent_average{f}", "hit ratio")], "percent", min=0, max=100), 8)
    g.add(ts("Writeback", [q(f"netdata_mem_writeback_MiB_average{f}", "{{dimension}}")], "mbytes", min=0), 8)
    g.add(ts("Transparent hugepages", [q(f"netdata_mem_thp_MiB_average{f}", "{{dimension}}")], "mbytes", min=0), 8)
    g.add(ts("ECC memory errors", [q(f"netdata_mem_edac_mc_errors_errors_average{f}", "{{dimension}}")], "short", min=0, desc="Only reported on hosts with EDAC capable memory controllers (xetorage)"), 24, 6)

    g.row("Disks")
    g.add(bargauge("Filesystem usage", [q(fs_pct(f", {N}", by="family"), "{{family}}")], "percent", 100, PCT_THRESHOLDS))
    g.add(bargauge("Inode usage", [q(f'100 * sum by (family)(netdata_disk_inodes_inodes_average{{{N}, dimension="used"}}) / sum by (family)(netdata_disk_inodes_inodes_average{f})', "{{family}}")], "percent", 100, PCT_THRESHOLDS))
    dev = lambda metric: lr(f"{metric}{f}", "device", "disk[a-z_]*" + D + "(.*)")
    g.add(ts("Disk I/O", [q(dev("netdata_disk_io_KiB_persec_average"), "{{device}} {{dimension}}")], "KiBs", min=0))
    g.add(ts("Disk utilization", [q(dev("netdata_disk_util___of_time_working_average"), "{{device}}")], "percent", min=0, max=100))
    g.add(ts("Disk latency (await)", [q(dev("netdata_disk_await_milliseconds_operation_average"), "{{device}} {{dimension}}")], "ms", min=0), 8)
    g.add(ts("Disk backlog", [q(dev("netdata_disk_backlog_milliseconds_average"), "{{device}}")], "ms", min=0), 8)
    g.add(ts("I/O pressure", [q(f"netdata_system_io_some_pressure_percentage_average{f}", "some {{dimension}}"), q(f"netdata_system_io_full_pressure_percentage_average{f}", "full {{dimension}}")], "percent", min=0), 8)

    g.row("Network")
    phys = f'{N}, chart!~"net{D}(veth|br-|docker|lo).*"'
    iface = lambda metric: lr(f"{metric}{{{phys}}}", "iface", "net[a-z_]*" + D + "(.*)")
    g.add(ts("Interface traffic", [q(iface("netdata_net_net_kilobits_persec_average"), "{{iface}} {{dimension}}")], "Kbits", min=0, desc="Virtual bridge and veth interfaces are excluded"))
    g.add(ts("Interface packets", [q(iface("netdata_net_packets_packets_persec_average"), "{{iface}} {{dimension}}")], "pps", min=0))
    g.add(ts("Interface drops", [q(iface("netdata_net_drops_drops_persec_average"), "{{iface}} {{dimension}}")], "pps", min=0), 8)
    g.add(ts("Interface errors", [q(iface("netdata_net_errors_errors_persec_average"), "{{iface}} {{dimension}}")], "pps", min=0), 8)
    g.add(ts("TCP sockets", [q(f"netdata_ip_tcpsock_active_connections_average{f}", "established"), q(f"netdata_ipv4_sockstat_tcp_sockets_sockets_average{f}", "{{dimension}}")], "short", min=0), 8)
    g.add(ts("TCP handshake", [q(f"netdata_ip_tcphandshake_events_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(ts("TCP errors", [q(f"netdata_ip_tcperrors_packets_persec_average{f}", "{{dimension}}")], "pps", min=0), 8)
    g.add(ts("TCP queue drops", [q(f"netdata_ip_tcp_accept_queue_packets_persec_average{f}", "accept {{dimension}}"), q(f"netdata_ip_tcp_syn_queue_packets_persec_average{f}", "syn {{dimension}}")], "pps", min=0), 8)
    g.add(ts("Conntrack entries", [q(f"netdata_netfilter_conntrack_sockets_active_connections_average{f}", "entries")], "short", min=0), 8)
    g.add(ts("UDP and IPv4 errors", [q(f"netdata_ipv4_udperrors_events_persec_average{f}", "udp {{dimension}}"), q(f"netdata_ipv4_errors_packets_persec_average{f}", "ipv4 {{dimension}}")], "pps", min=0), 8)
    g.add(ts("IPv6 traffic", [q(f"netdata_system_ipv6_kilobits_persec_average{f}", "{{dimension}}")], "Kbits", min=0), 8)

    g.row("System")
    g.add(ts("Process states", [q(f"netdata_system_processes_state_processes_average{f}", "{{dimension}}")], "short", stack=True, min=0))
    g.add(ts("File descriptors", [q(f"netdata_system_file_nr_utilization_percentage_average{f}", "utilization")], "percent", min=0), 6)
    g.add(ts("Entropy", [q(f"netdata_system_entropy_entropy_average{f}", "entropy")], "short", min=0), 6)
    g.add(systemd_units_table(N), 12, 10)
    g.add(ts("Logged in sessions", [q(f"netdata_logind_sessions_sessions_average{f}", "{{dimension}}")], "short", min=0, stack=True), 6, 5)
    g.add(ts("fail2ban", [q(f"sum(netdata_fail2ban_jail_banned_ips_addresses_average{f})", "banned IPs"), q(f"sum(netdata_fail2ban_jail_active_failures_failures_average{f})", "active failures")], "short", min=0), 6, 5)
    g.add(ts("Clock sync offset", [q(f"netdata_system_clock_sync_offset_milliseconds_average{f}", "offset")], "ms"), 6, 5)
    g.add(ts("Anomaly rate", [q(f"max(netdata_anomaly_detection_anomaly_rate_percentage_average{f})", "anomaly rate")], "percent", min=0), 6, 5)

    g.row("Containers")
    g.add(ts("Top containers by CPU", [q(lr(f"topk(10, sum by (chart)(netdata_cgroup_cpu_percentage_average{{{N}, chart=~\"cgroup_.*{D}cpu\"}}))", "container", "cgroup_(.*)" + D + "cpu"), "{{container}}")], "percent", min=0, legend="table", calcs=["mean", "max", "lastNotNull"]))
    g.add(ts("Top containers by memory", [q(lr(f"topk(10, netdata_cgroup_mem_usage_MiB_average{{{N}, dimension=\"ram\", chart=~\"cgroup_.*{D}mem_usage\"}})", "container", "cgroup_(.*)" + D + "mem_usage"), "{{container}}")], "mbytes", min=0, legend="table", calcs=["mean", "max", "lastNotNull"]))
    g.add(container_health_table(N), 24, 10)
    return dashboard("host", "Host", g, [NODE_VAR], description="Detailed view of a single host from Netdata metrics")


def containers():
    g = Grid()
    cv = f"cgroup_(${{container:regex}})"
    f = f"{{{N}}}"
    g.row("Overview")
    g.add(stat("Running", [q(f'netdata_docker_containers_state_containers_average{{{N}, dimension="running"}}')], "short"), 3, 4)
    g.add(stat("Exited", [q(f'netdata_docker_containers_state_containers_average{{{N}, dimension="exited"}}')], "short", ZERO_YELLOW), 3, 4)
    g.add(stat("Healthy", [q(f'netdata_docker_containers_health_status_containers_average{{{N}, dimension="healthy"}}')], "short"), 3, 4)
    g.add(stat("Unhealthy", [q(f'netdata_docker_containers_health_status_containers_average{{{N}, dimension=~"unhealthy|not_running_unhealthy"}}')], "short", ZERO_RED), 3, 4)
    g.add(stat("No healthcheck", [q(f'netdata_docker_containers_health_status_containers_average{{{N}, dimension="no_healthcheck"}}')], "short", ZERO_YELLOW), 3, 4)
    g.add(stat("Images", [q(f'netdata_docker_images_images_average{{{N}, dimension="active"}}')], "short"), 3, 4)
    g.add(stat("Dangling images", [q(f'netdata_docker_images_images_average{{{N}, dimension="dangling"}}')], "short", ZERO_YELLOW), 3, 4)
    g.add(stat("Images size", [q(f"netdata_docker_images_size_bytes_average{f}")], "bytes"), 3, 4)
    g.add(container_health_table(N), 24, 10)

    g.row("Resources")
    cg = lambda metric, suffix, extra="": lr(f"{metric}{{{N}{extra}, chart=~\"{cv}{D}{suffix}\"}}", "container", "cgroup_(.*)" + D + suffix)
    g.add(ts("CPU", [q(f"sum by (container)({cg('netdata_cgroup_cpu_percentage_average', 'cpu')})", "{{container}}")], "percent", min=0, legend="table", calcs=["mean", "max", "lastNotNull"]))
    g.add(ts("Memory (RAM)", [q(cg("netdata_cgroup_mem_usage_MiB_average", "mem_usage", ', dimension="ram"'), "{{container}}")], "mbytes", min=0, legend="table", calcs=["mean", "max", "lastNotNull"]))
    g.add(ts("Memory limit utilization", [q(cg("netdata_cgroup_mem_utilization_percentage_average", "mem_utilization"), "{{container}}")], "percent", min=0, max=100, desc="Only containers with a memory limit report this"))
    g.add(ts("Swap", [q(cg("netdata_cgroup_mem_usage_MiB_average", "mem_usage", ', dimension="swap"'), "{{container}}")], "mbytes", min=0))
    net = lambda dim: f"sum by (container)({lr(f'netdata_cgroup_net_net_kilobits_persec_average{{{N}, dimension=\"{dim}\", chart=~\"{cv}{D}net_eth.*\"}}', 'container', 'cgroup_(.*)' + D + 'net_eth.*')})"
    g.add(ts("Network received", [q(net("received"), "{{container}}")], "Kbits", min=0))
    g.add(ts("Network sent", [q(net("sent"), "{{container}}")], "Kbits", min=0))
    g.add(ts("Disk read", [q(cg("netdata_cgroup_io_KiB_persec_average", "io", ', dimension="read"'), "{{container}}")], "KiBs", min=0))
    g.add(ts("Disk write", [q(cg("netdata_cgroup_io_KiB_persec_average", "io", ', dimension="write"'), "{{container}}")], "KiBs", min=0))
    g.add(ts("Processes", [q(cg("netdata_cgroup_pids_current_pids_average", "pids_current"), "{{container}}")], "short", min=0), 8)
    g.add(ts("CPU throttled", [q(cg("netdata_cgroup_throttled_percentage_average", "throttled"), "{{container}}")], "percent", min=0), 8)
    g.add(ts("Page faults", [q(cg("netdata_cgroup_pgfaults_MiB_persec_average", "pgfaults", ', dimension="pgfault"'), "{{container}}")], "MiBs", min=0), 8)
    g.add(ts("CPU pressure (some 10s)", [q(cg("netdata_cgroup_cpu_some_pressure_percentage_average", "cpu_some_pressure", ', dimension="some 10"'), "{{container}}")], "percent", min=0), 8)
    g.add(ts("Memory pressure (some 10s)", [q(cg("netdata_cgroup_memory_some_pressure_percentage_average", "mem_some_pressure", ', dimension="some 10"'), "{{container}}")], "percent", min=0), 8)
    g.add(ts("I/O pressure (some 10s)", [q(cg("netdata_cgroup_io_some_pressure_percentage_average", "io_some_pressure", ', dimension="some 10"'), "{{container}}")], "percent", min=0), 8)

    g.row("Logs")
    g.add(hits("Log volume by container", '{job="docker", node="$node", container=~"${container:regex}"}', "container"), 24, 6)
    g.add(logs("Container logs", '{job="docker", node="$node", container=~"${container:regex}"}'), 24, 16)
    container_var = var_query("container", f'label_values(netdata_cgroup_cpu_percentage_average{{{N}}}, chart)', "Container", multi=True, include_all=True, regex=r"/^cgroup_(.*)\.cpu$/")
    return dashboard("containers", "Containers", g, [NODE_VAR, container_var], description="Per-container resource usage from Netdata cgroup metrics and container logs from VictoriaLogs")


def logs_dashboard():
    g = Grid()
    base = '{node=~"${node:regex}", job=~"${job:regex}"}'
    search = " ${search:raw}"
    g.add(hits("Log volume by host", base + search, "node"), 8, 7)
    g.add(hits("Log volume by level", base + search, "level"), 8, 7)
    g.add(hits("Errors by host", f"{base} ({ERR_LEVEL} OR {ERR_MSG})" + search, "node"), 8, 7)
    g.add(logs("Logs", base + search, 1000), 24, 18)
    g.add(hits("Journal volume by unit", '{node=~"${node:regex}", job="journal"}' + search, "unit"), 12, 8)
    g.add(hits("Docker volume by container", '{node=~"${node:regex}", job="docker"}' + search, "container"), 12, 8)
    g.add(logs("Kernel messages", '{node=~"${node:regex}", job="journal", transport="kernel"}' + search, 300), 24, 12)
    variables = [
        var_query("node", "label_values(netdata_system_uptime_seconds_average, instance)", "Host", multi=True, include_all=True),
        var_custom("job", ["journal", "docker"], "Source"),
        var_text("search", "Filter (LogsQL)"),
    ]
    return dashboard("logs", "Logs", g, variables, refresh="1m", time_from="now-1h", description="Journal and container logs shipped by Alloy into VictoriaLogs. The filter box accepts any LogsQL filter, for example error, unit:sshd or container:traefik")


def traefik():
    g = Grid()
    ep = 'entrypoint="websecure"'
    g.row("Overview")
    g.add(stat("Requests/s", [q(f"sum({rate(f'traefik_entrypoint_requests_total{{{ep}}}')})")], "reqps", decimals=1, graph="area"), 4, 4)
    g.add(stat("5xx/s", [q(f"sum({rate(f'traefik_entrypoint_requests_total{{{ep}, code=~\"5..\"}}')}) or vector(0)")], "reqps", thresholds("green", (0.1, "yellow"), (1, "red")), decimals=2, graph="area"), 4, 4)
    g.add(stat("p95 latency", [q(f"histogram_quantile(0.95, sum by (le)({rate(f'traefik_entrypoint_request_duration_seconds_bucket{{{ep}}}')}))")], "s", thresholds("green", (1, "yellow"), (5, "red")), decimals=2, graph="area"), 4, 4)
    g.add(stat("Open connections", [q("sum(traefik_open_connections)")], "short"), 4, 4)
    g.add(stat("Config reload", [q("traefik_config_last_reload_success")], mappings=OK_MAP, thresholds_=thresholds("red", (1, "green"))), 4, 4)
    g.add(stat("Certificate expiry", [q("(min(traefik_tls_certs_not_after) - time()) / 86400")], "d", thresholds("red", (14, "yellow"), (30, "green")), decimals=0), 4, 4)

    g.row("Traffic")
    g.add(ts("Requests by entrypoint", [q(f"sum by (entrypoint)({rate('traefik_entrypoint_requests_total')})", "{{entrypoint}}")], "reqps", min=0))
    g.add(ts("Requests by status class", [q(f"sum({rate(f'traefik_entrypoint_requests_total{{{ep}, code=~\"{c}..\"}}')})", f"{c}xx") for c in "2345"], "reqps", min=0, stack=True, overrides=[override("2xx", {"color": {"mode": "fixed", "fixedColor": "green"}}), override("3xx", {"color": {"mode": "fixed", "fixedColor": "blue"}}), override("4xx", {"color": {"mode": "fixed", "fixedColor": "yellow"}}), override("5xx", {"color": {"mode": "fixed", "fixedColor": "red"}})]))
    g.add(ts("Requests by service", [q(f"sum by (service)({rate('traefik_service_requests_total')}) > 0", "{{service}}")], "reqps", min=0, legend="table", calcs=["mean", "max"]))
    g.add(ts("5xx by service", [q(f"sum by (service)({rate('traefik_service_requests_total{code=~\"5..\"}')}) > 0", "{{service}}")], "reqps", min=0))
    g.add(ts("Latency (websecure)", [q(f"histogram_quantile({p}, sum by (le)({rate(f'traefik_entrypoint_request_duration_seconds_bucket{{{ep}}}')}))", f"p{int(p * 100)}") for p in (0.5, 0.95, 0.99)], "s", min=0))
    g.add(ts("p95 latency by service", [q(f"histogram_quantile(0.95, sum by (le, service)({rate('traefik_service_request_duration_seconds_bucket')})) > 0", "{{service}}")], "s", min=0, legend="table", calcs=["mean", "max"]))
    g.add(ts("Bandwidth", [q(f"sum({rate(f'traefik_entrypoint_requests_bytes_total{{{ep}}}')})", "request bytes in"), q(f"-sum({rate(f'traefik_entrypoint_responses_bytes_total{{{ep}}}')})", "response bytes out")], "Bps", desc="Responses are drawn negative"))
    g.add(ts("Open connections by entrypoint", [q("sum by (entrypoint)(traefik_open_connections)", "{{entrypoint}}")], "short", min=0))
    g.add(ts("Config reloads", [q(rate("traefik_config_reloads_total"), "reloads")], "ops", min=0, bars=True, fill=80), 8)
    g.add(ts("TLS requests share", [q(f"sum({rate(f'traefik_entrypoint_requests_tls_total{{{ep}}}')}) / sum({rate(f'traefik_entrypoint_requests_total{{{ep}}}')})", "tls")], "percentunit", min=0, max=1), 8)
    g.add(ts("Traefik container", [q(f'sum(netdata_cgroup_cpu_percentage_average{{chart="cgroup_traefik.cpu"}})', "cpu %"), q(f'netdata_cgroup_mem_usage_MiB_average{{chart="cgroup_traefik.mem_usage", dimension="ram"}}', "memory MiB")], "short", min=0), 8)

    g.row("Tables")
    g.add(
        table(
            "Services over the selected range",
            [
                q("sum by (service)(increase(traefik_service_requests_total[$__range])) > 0", instant=True, table=True),
                q('sum by (service)(increase(traefik_service_requests_total{code=~"5.."}[$__range]))', instant=True, table=True),
                q("histogram_quantile(0.95, sum by (le, service)(rate(traefik_service_request_duration_seconds_bucket[$__range])))", instant=True, table=True),
                q("sum by (service)(increase(traefik_service_responses_bytes_total[$__range]))", instant=True, table=True),
            ],
            [{"id": "merge", "options": {}}, organize(("Time",), {"Value #A": "requests", "Value #B": "5xx", "Value #C": "p95 latency", "Value #D": "bytes out"})],
            [override("requests", {"unit": "short", "decimals": 0}), override("5xx", {"unit": "short", "decimals": 0, "thresholds": ZERO_RED, "custom.cellOptions": {"type": "color-text"}}), override("p95 latency", {"unit": "s", "decimals": 3}), override("bytes out", {"unit": "bytes", "decimals": 1})],
            sort=("requests", True),
        ),
        16,
        12,
    )
    g.add(
        table(
            "TLS certificates",
            [q("traefik_tls_certs_not_after * 1000", instant=True, table=True)],
            [organize(("Time", "__name__", "job", "instance", "node", "host"), {"Value": "expires", "cn": "common name"}, ["common name", "sans", "expires", "serial"])],
            [override("expires", {"unit": "dateTimeFromNow"})],
        ),
        8,
        12,
    )
    return dashboard("traefik", "Traefik", g, description="Reverse proxy traffic on neoxetflix")


def media():
    g = Grid()
    arr_queue = lambda app: q(f"sum by (status)({app}_queue_total)", "{{status}}")

    def arr_common(app, label):
        g.add(stat("Queue", [q(f"sum({app}_queue_total) or vector(0)")], "short", graph="area"), 3, 4)
        g.add(stat("Health issues", [q(f"count({app}_system_health_issues) or vector(0)")], "short", ZERO_YELLOW), 3, 4)
        g.add(stat("Status", [q(f"{app}_system_status")], mappings=OK_MAP, thresholds_=thresholds("red", (1, "green"))), 3, 4)

    g.row("Sonarr")
    g.add(stat("Series", [q("sonarr_series_total", "total"), q("sonarr_series_monitored_total", "monitored")], "short", text_mode="value_and_name"), 4, 4)
    g.add(stat("Episodes", [q("sonarr_episode_total", "total"), q("sonarr_episode_downloaded_total", "downloaded")], "short", text_mode="value_and_name"), 4, 4)
    g.add(stat("Missing", [q("sonarr_episode_missing_total")], "short", ZERO_YELLOW), 2, 4)
    g.add(stat("Cutoff unmet", [q("sonarr_episode_cutoff_unmet_total")], "short"), 2, 4)
    g.add(stat("Library size", [q("sonarr_series_filesize_bytes")], "bytes", decimals=2), 3, 4)
    arr_common("sonarr", "Sonarr")
    g.add(ts("Queue by status", [arr_queue("sonarr")], "short", min=0, stack=True), 8, 7)
    g.add(bargauge("Episodes by quality", [q("sonarr_episode_quality_total > 0", "{{quality}}")], "short"), 8, 7)
    g.add(bargauge("Root folder free space", [q("sonarr_rootfolder_freespace_bytes", "{{path}}")], "bytes"), 8, 7)

    g.row("Radarr")
    g.add(stat("Movies", [q("radarr_movie_total", "total"), q("radarr_movie_monitored_total", "monitored"), q("radarr_movie_downloaded_total", "downloaded")], "short", text_mode="value_and_name"), 6, 4)
    g.add(stat("Missing", [q("radarr_movie_missing_total")], "short", ZERO_YELLOW), 2, 4)
    g.add(stat("Wanted", [q("radarr_movie_wanted_total")], "short"), 2, 4)
    g.add(stat("Cutoff unmet", [q("radarr_movie_cutoff_unmet_total")], "short"), 2, 4)
    g.add(stat("Library size", [q("radarr_movie_filesize_total")], "bytes", decimals=2), 3, 4)
    arr_common("radarr", "Radarr")
    g.add(ts("Queue by status", [arr_queue("radarr")], "short", min=0, stack=True), 8, 7)
    g.add(bargauge("Movies by quality", [q("radarr_movie_quality_total > 0", "{{quality}}")], "short"), 8, 7)
    g.add(bargauge("Root folder free space", [q("radarr_rootfolder_freespace_bytes", "{{path}}")], "bytes"), 8, 7)

    g.row("Prowlarr")
    g.add(stat("Indexers", [q("prowlarr_indexer_total", "total"), q("prowlarr_indexer_enabled_total", "enabled")], "short", text_mode="value_and_name"), 4, 4)
    g.add(stat("Unavailable indexers", [q("sum(prowlarr_indexer_unavailable) or vector(0)")], "short", ZERO_RED), 4, 4)
    g.add(stat("Queries", [q("sum(prowlarr_indexer_queries_total)")], "short"), 4, 4)
    g.add(stat("Grabs", [q("sum(prowlarr_indexer_grabs_total)")], "short"), 4, 4)
    g.add(stat("Failed queries", [q("sum(prowlarr_indexer_failed_queries_total)")], "short", ZERO_YELLOW), 4, 4)
    g.add(stat("Status", [q("prowlarr_system_status")], mappings=OK_MAP, thresholds_=thresholds("red", (1, "green"))), 4, 4)
    g.add(bargauge("Queries by indexer", [q("prowlarr_indexer_queries_total > 0", "{{indexer}}")], "short"), 8, 9)
    g.add(bargauge("Grabs by indexer", [q("prowlarr_indexer_grabs_total > 0", "{{indexer}}")], "short"), 8, 9)
    g.add(bargauge("Average response time", [q("prowlarr_indexer_average_response_time_ms > 0", "{{indexer}}")], "ms", thresholds_=thresholds("green", (1000, "yellow"), (3000, "red"))), 8, 9)
    g.add(bargauge("Failed queries by indexer", [q("prowlarr_indexer_failed_queries_total > 0", "{{indexer}}")], "short", thresholds_=thresholds("yellow")), 8, 7)
    g.add(bargauge("Queries by user agent", [q("prowlarr_user_agent_queries_total > 0", "{{user_agent}}")], "short"), 8, 7)
    g.add(bargauge("VIP expiry", [q("prowlarr_indexer_vip_expires_in_seconds / 86400 > 0", "{{indexer}}")], "d", thresholds_=thresholds("red", (14, "yellow"), (30, "green"))), 8, 7)

    g.row("Bazarr")
    g.add(stat("Episode subtitles", [q("bazarr_episode_subtitles_downloaded_total", "downloaded"), q("bazarr_episode_subtitles_missing_total", "missing"), q("bazarr_episode_subtitles_wanted_total", "wanted")], "short", text_mode="value_and_name"), 6, 4)
    g.add(stat("Movie subtitles", [q("bazarr_movie_subtitles_downloaded_total", "downloaded"), q("bazarr_movie_subtitles_missing_total", "missing"), q("bazarr_movie_subtitles_wanted_total", "wanted")], "short", text_mode="value_and_name"), 6, 4)
    g.add(stat("Health issues", [q("count(bazarr_system_health_issues) or vector(0)")], "short", ZERO_YELLOW), 3, 4)
    g.add(stat("Status", [q("bazarr_system_status")], mappings=OK_MAP, thresholds_=thresholds("red", (1, "green"))), 3, 4)
    g.add(stat("Scrape duration", [q("bazarr_scrape_duration_seconds")], "s", decimals=2), 3, 4)
    g.add(stat("Subtitle files size", [q("bazarr_subtitles_filesize_total")], "bytes", decimals=2), 3, 4)
    g.add(bargauge("Subtitles by language", [q("bazarr_subtitles_language_total > 0", "{{language}}")], "short"), 8, 8)
    g.add(bargauge("Subtitles by provider", [q("bazarr_subtitles_provider_total > 0", "{{provider}}")], "short"), 8, 8)
    g.add(bargauge("Subtitles by score", [q("bazarr_subtitles_score_total > 0", "{{score}}")], "short"), 8, 8)
    g.add(ts("Missing subtitles", [q("bazarr_episode_subtitles_missing_total", "episodes"), q("bazarr_movie_subtitles_missing_total", "movies")], "short", min=0), 24, 6)

    g.row("SABnzbd")
    g.add(stat("Speed", [q("sabnzbd_speed_bps")], "Bps", decimals=1, graph="area"), 4, 4)
    g.add(stat("Queue", [q("sabnzbd_queue_length")], "short"), 3, 4)
    g.add(stat("Remaining", [q("sabnzbd_remaining_bytes")], "bytes", decimals=1), 3, 4)
    g.add(stat("ETA", [q("sabnzbd_time_estimate_seconds")], "dtdurations", decimals=0), 3, 4)
    g.add(stat("State", [q("sabnzbd_paused")], mappings=mapping({"0": ("running", "green"), "1": ("paused", "yellow")}), thresholds_=ZERO_YELLOW), 3, 4)
    g.add(stat("Warnings", [q("sabnzbd_queue_warnings")], "short", ZERO_YELLOW), 2, 4)
    g.add(stat("Article cache", [q("sabnzbd_article_cache_bytes", "bytes"), q("sabnzbd_article_cache_articles", "articles")], "bytes", text_mode="value_and_name"), 3, 4)
    g.add(stat("Downloaded total", [q("sabnzbd_downloaded_bytes")], "bytes", decimals=2), 3, 4)
    g.add(ts("Download speed", [q("sabnzbd_speed_bps", "speed")], "Bps", min=0), 12, 7)
    g.add(ts("Queue", [q("sabnzbd_queue_length", "items"), q("sabnzbd_remaining_bytes", "remaining bytes")], "short", min=0, overrides=[override("remaining bytes", {"unit": "bytes", "custom.axisPlacement": "right"})]), 12, 7)
    g.add(bargauge("Disk usage", [q("100 * sabnzbd_disk_used_bytes / sabnzbd_disk_total_bytes", "{{folder}}")], "percent", 100, PCT_THRESHOLDS), 8, 6)
    g.add(bargauge("Article success rate by server", [q("100 * sabnzbd_server_articles_success / sabnzbd_server_articles_total", "{{server}}")], "percent", 100, thresholds("red", (90, "yellow"), (98, "green"))), 8, 6)
    g.add(bargauge("Downloaded by server", [q("sabnzbd_server_downloaded_bytes", "{{server}}")], "bytes"), 8, 6)

    g.row("qBittorrent")
    states = ["downloading", "seeding", "paused", "checking", "error"]
    g.add(stat("Torrents", [q(f"sum(qbittorrent_torrents_{s})", s) for s in states], "short", text_mode="value_and_name"), 10, 4)
    g.add(stat("Session", [q(f"sum(qbittorrent_session_download_bytes)", "down"), q(f"sum(qbittorrent_session_upload_bytes)", "up")], "bytes", decimals=1, text_mode="value_and_name"), 5, 4)
    g.add(stat("All time", [q(f"sum(qbittorrent_alltime_download_bytes)", "down"), q(f"sum(qbittorrent_alltime_upload_bytes)", "up")], "bytes", decimals=1, text_mode="value_and_name"), 5, 4)
    g.add(stat("Connection", [q("min(qbittorrent_instance_connection_status)")], mappings=mapping({"1": ("connected", "green"), "0": ("disconnected", "red")}), thresholds_=thresholds("red", (1, "green"))), 2, 4)
    g.add(stat("Scrape errors", [q(f"sum({rate('qbittorrent_scrape_errors_total')}) or vector(0)")], "ops", ZERO_YELLOW, decimals=2), 2, 4)
    g.add(ts("Torrents by state", [q(f"sum(qbittorrent_torrents_{s})", s) for s in states], "short", min=0, stack=True), 12, 7)
    g.add(ts("Transfer rate", [q(f"sum({rate('qbittorrent_session_download_bytes')})", "download"), q(f"-sum({rate('qbittorrent_session_upload_bytes')})", "upload")], "Bps", desc="Upload is drawn negative"), 12, 7)
    g.add(bargauge("Torrents by tracker", [q("topk(15, sum by (tracker_name)(qbittorrent_tracker_torrents))", "{{tracker_name}}")], "short"), 8, 8)
    g.add(bargauge("Uploaded by tracker", [q("topk(15, sum by (tracker_name)(qbittorrent_tracker_uploaded_bytes))", "{{tracker_name}}")], "bytes"), 8, 8)
    g.add(bargauge("Size by tracker", [q("topk(15, sum by (tracker_name)(qbittorrent_tracker_total_size_bytes))", "{{tracker_name}}")], "bytes"), 8, 8)
    g.add(ts("qBittorrent container", [q('sum(netdata_cgroup_cpu_percentage_average{chart="cgroup_qbittorrent.cpu"})', "cpu %"), q('netdata_cgroup_mem_usage_MiB_average{chart="cgroup_qbittorrent.mem_usage", dimension="ram"}', "memory MiB")], "short", min=0), 12, 6)
    g.add(ts("qBittorrent host interface", [q('netdata_net_net_kilobits_persec_average{instance="xetorage", chart="net.enp7s0"}', "{{dimension}}")], "Kbits", min=0), 12, 6)

    g.row("Plex")
    g.add(ts("Plex container CPU", [q('sum(netdata_cgroup_cpu_percentage_average{chart="cgroup_plex.cpu"})', "plex"), q('sum(netdata_cgroup_cpu_percentage_average{chart="cgroup_wireguard.cpu"})', "wireguard")], "percent", min=0), 8, 7)
    g.add(ts("Plex container memory", [q('netdata_cgroup_mem_usage_MiB_average{chart="cgroup_plex.mem_usage", dimension="ram"}', "plex")], "mbytes", min=0), 8, 7)
    g.add(ts("Plex network", [q(f'sum(netdata_cgroup_net_net_kilobits_persec_average{{chart=~"cgroup_plex{D}net_eth.*", dimension="received"}})', "received"), q(f'-sum(netdata_cgroup_net_net_kilobits_persec_average{{chart=~"cgroup_plex{D}net_eth.*", dimension="sent"}})', "sent")], "Kbits", desc="Sent is drawn negative"), 8, 7)
    g.add(ts("Plex disk I/O", [q('netdata_cgroup_io_KiB_persec_average{chart="cgroup_plex.io"}', "{{dimension}}")], "KiBs", min=0), 8, 6)
    g.add(ts("Library NFS mount", [q('netdata_nfs_rpc_calls_persec_average{instance="neoxetflix"}', "{{dimension}}")], "ops", min=0), 8, 6)
    g.add(stat("NFS directories present", [q('sum(netdata_filecheck_dir_existence_status_status_average{instance="neoxetflix", dimension="exist"})')], "short", thresholds("red", (4, "green")), desc="Netdata filecheck on the storage mounts used by Plex and the arr stack"), 8, 6)

    g.row("Kopia")
    g.add(ts("Blob transfer", [q(f"sum({rate('kopia_blob_upload_bytes_total')})", "upload"), q(f"-sum({rate('kopia_blob_download_full_blob_bytes_total')} + {rate('kopia_blob_download_partial_blob_bytes_total')})", "download")], "Bps", desc="Download is drawn negative"), 8, 7)
    g.add(ts("Blob errors", [q(f"sum({rate('kopia_blob_errors_total')})", "errors")], "ops", min=0, bars=True, fill=80), 8, 7)
    g.add(ts("Blob storage latency p95", [q(f"histogram_quantile(0.95, sum by (le)({rate('kopia_blob_storage_latency_ms_bucket')}))", "p95")], "ms", min=0), 8, 7)
    g.add(ts("Content written", [q(f"sum({rate('kopia_content_write_bytes_total')})", "written"), q(f"sum({rate('kopia_content_hashed_bytes_total')})", "hashed"), q(f"sum({rate('kopia_content_deduplicated_bytes_total')})", "deduplicated")], "Bps", min=0), 8, 6)
    g.add(ts("Cache hit ratio", [q(f"sum({rate('kopia_cache_hit_total')}) / (sum({rate('kopia_cache_hit_total')}) + sum({rate('kopia_cache_miss_total')}))", "hit ratio")], "percentunit", min=0, max=1), 8, 6)
    g.add(ts("Kopia process", [q('process_resident_memory_bytes{job="kopia"}', "memory"), q(f"{rate('process_cpu_seconds_total{job=\"kopia\"}')} * 100", "cpu %")], "bytes", min=0, overrides=[override("cpu %", {"unit": "percent", "custom.axisPlacement": "right"})]), 8, 6)

    g.row("Authelia")
    anm = lambda n: f'{{__name__=~"{n}(_total)?"}}'
    g.add(ts("Requests by status", [q(f"sum by (code)({rate(anm('authelia_request'))})", "{{code}}")], "reqps", min=0, stack=True), 8, 7)
    g.add(ts("Forward auth decisions", [q(f"sum by (code)({rate(anm('authelia_authz'))})", "{{code}}")], "reqps", min=0), 8, 7)
    g.add(ts("Authentications", [q(f"sum by (success, banned)({rate(anm('authelia_authn'))})", "success={{success}} banned={{banned}}"), q(f"sum by (type, success)({rate(anm('authelia_authn_second_factor'))})", "2fa {{type}} success={{success}}")], "ops", min=0), 8, 7)
    g.add(ts("Request latency p95", [q(f"histogram_quantile(0.95, sum by (le)({rate('authelia_request_duration_bucket')}))", "p95")], "s", min=0), 12, 6)
    g.add(ts("Authelia container", [q('sum(netdata_cgroup_cpu_percentage_average{chart="cgroup_authelia.cpu"})', "cpu %"), q('netdata_cgroup_mem_usage_MiB_average{chart="cgroup_authelia.mem_usage", dimension="ram"}', "memory MiB")], "short", min=0), 12, 6)
    return dashboard("media", "Media stack", g, refresh="1m", description="Sonarr, Radarr, Prowlarr, Bazarr and SABnzbd through exportarr, qBittorrent through qui, plus Plex, Kopia and Authelia")


def storage():
    g = Grid()
    f = f"{{{N}}}"
    g.row("ZFS")
    g.add(stat("ARC size", [q(f'netdata_zfs_arc_size_MiB_average{{{N}, dimension="arcsz"}}')], "mbytes", decimals=0), 3, 4)
    g.add(stat("ARC hit ratio", [q(f'netdata_zfs_hits_percentage_average{{{N}, dimension="hits"}}')], "percent", thresholds("red", (80, "yellow"), (95, "green")), decimals=1), 3, 4)
    g.add(stat("Demand data hit ratio", [q(f'netdata_zfs_demand_data_hits_percentage_average{{{N}, dimension="hits"}}')], "percent", thresholds("red", (80, "yellow"), (95, "green")), decimals=1), 3, 4)
    g.add(stat("Unhealthy vdevs", [q(f'count(netdata_zfspool_vdev_health_state_state_average{{{N}, dimension!="online"}} == 1) or vector(0)')], "short", ZERO_RED), 3, 4)
    g.add(stat("Failed RAID disks", [q(f"sum(netdata_md_health_failed_disks_average{f}) or vector(0)")], "short", ZERO_RED), 3, 4)
    g.add(stat("SMART failures", [q(f'count(netdata_smartctl_device_smart_status_status_average{{{N}, dimension="failed"}} == 1) or vector(0)')], "short", ZERO_RED), 3, 4)
    g.add(stat("Hottest drive", [q(f"max(netdata_smartctl_device_temperature_Celsius_average{f})")], "celsius", thresholds("green", (45, "yellow"), (55, "red")), decimals=0), 3, 4)
    g.add(stat("Pending sectors", [q(f"sum(netdata_smartctl_device_smart_attr_current_pending_sector_sectors_average{f}) or vector(0)")], "short", ZERO_RED), 3, 4)
    g.add(ts("ARC size", [q(f"netdata_zfs_arc_size_MiB_average{f}", "{{dimension}}")], "mbytes", min=0), 8)
    g.add(ts("ARC hits and misses", [q(f"netdata_zfs_hits_rate_events_persec_average{f}", "{{dimension}}")], "ops", min=0, stack=True), 8)
    g.add(ts("ARC reads by type", [q(f"netdata_zfs_reads_reads_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(ts("Hit ratios", [q(f'netdata_zfs_dhits_percentage_average{{{N}, dimension="hits"}}', "demand"), q(f'netdata_zfs_phits_percentage_average{{{N}, dimension="hits"}}', "prefetch"), q(f'netdata_zfs_mhits_percentage_average{{{N}, dimension="hits"}}', "metadata"), q(f'netdata_zfs_l2hits_percentage_average{{{N}, dimension="hits"}}', "l2")], "percent", min=0, max=100), 8)
    g.add(ts("ARC breakdown", [q(f"netdata_zfs_arc_size_breakdown_percentage_average{f}", "{{dimension}}")], "percent", min=0, max=100, stack=True), 8)
    g.add(ts("ARC throughput", [q(f"netdata_zfs_bytes_KiB_persec_average{f}", "{{dimension}}")], "KiBs", min=0), 8)
    g.add(ts("Important operations", [q(f"netdata_zfs_important_ops_operations_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(ts("Memory operations", [q(f"netdata_zfs_memory_ops_operations_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(state_table("Pool vdev health", f"netdata_zfspool_vdev_health_state_state_average{f}", "vdev", "zfspool" + D + "vdev_(.*)_health_state", "vdev", {"online": "green", "degraded": "yellow", "faulted": "red", "offline": "red", "removed": "red", "suspended": "red", "unavail": "red"}), 8)

    g.row("RAID (mdstat)")
    md = lambda metric: lr(f"{metric}{f}", "array", "mdstat" + D + "(md[0-9]+)_.*")
    g.add(ts("Failed disks", [q(f"netdata_md_health_failed_disks_average{f}", "{{dimension}}")], "short", min=0), 8, 6)
    g.add(ts("Disks in use / down", [q(md("netdata_md_disks_disks_average"), "{{array}} {{dimension}}")], "short", min=0), 8, 6)
    g.add(ts("Operation progress", [q(f"{md('netdata_md_status_percent_average')} > 0", "{{array}} {{dimension}}")], "percent", min=0, max=100), 8, 6)
    g.add(ts("Operation speed", [q(md("netdata_md_operation_speed_KiB_persec_average"), "{{array}}")], "KiBs", min=0), 8, 6)
    g.add(ts("Estimated finish", [q(md("netdata_md_expected_time_until_operation_finish_seconds_average"), "{{array}}")], "s", min=0), 8, 6)
    g.add(ts("Mismatch count", [q(md("netdata_md_mismatch_cnt_unsynchronized_blocks_average"), "{{array}}")], "short", min=0), 8, 6)

    g.row("SMART")
    sm = lambda metric, flt="": lr(f"{metric}{{{N}{flt}}}", "device", "smartctl" + D + "device_(.*)_type_.*")
    g.add(ts("Drive temperature", [q(sm("netdata_smartctl_device_temperature_Celsius_average"), "{{device}}")], "celsius", thresholds_=thresholds("green", (45, "yellow"), (55, "red"))))
    g.add(ts("Power on time", [q(sm("netdata_smartctl_device_power_on_time_seconds_average"), "{{device}}")], "dtdurations", min=0))
    g.add(ts("Reallocated sectors", [q(sm("netdata_smartctl_device_smart_attr_reallocated_sector_ct_sectors_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("Pending sectors", [q(sm("netdata_smartctl_device_smart_attr_current_pending_sector_sectors_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("Offline uncorrectable", [q(sm("netdata_smartctl_device_smart_attr_offline_uncorrectable_sectors_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("UDMA CRC errors", [q(sm("netdata_smartctl_device_smart_attr_udma_crc_error_count_errors_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("Reported uncorrectable", [q(sm("netdata_smartctl_device_smart_attr_reported_uncorrect_errors_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("Load cycle count", [q(sm("netdata_smartctl_device_smart_attr_load_cycle_count_events_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("Spin retries", [q(sm("netdata_smartctl_device_smart_attr_spin_retry_count_events_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("ATA error log entries", [q(sm("netdata_smartctl_device_ata_smart_error_log_count_logs_average"), "{{device}}")], "short", min=0), 6)
    g.add(state_table("SMART status", f"netdata_smartctl_device_smart_status_status_average{f}", "device", "smartctl" + D + "device_(.*)_type_.*", "device", {"passed": "green", "failed": "red"}), 24, 6)

    g.row("NVMe")
    nv = lambda metric: lr(f"{metric}{f}", "device", "nvme" + D + "nvme_device_[a-z_0-9]+_(nvme[0-9]+)")
    g.add(ts("Composite temperature", [q(nv("netdata_nvme_device_composite_temperature_celsius_average"), "{{device}}")], "celsius", thresholds_=thresholds("green", (60, "yellow"), (70, "red"))), 8)
    g.add(ts("Available spare", [q(nv("netdata_nvme_device_available_spare_perc_percentage_average"), "{{device}}")], "percent", min=0, max=100), 8)
    g.add(ts("Endurance used", [q(nv("netdata_nvme_device_estimated_endurance_perc_percentage_average"), "{{device}}")], "percent", min=0, max=100), 8)
    g.add(ts("Media errors", [q(nv("netdata_nvme_device_media_errors_rate_errors_persec_average"), "{{device}}")], "ops", min=0), 6)
    g.add(ts("Error log entries", [q(nv("netdata_nvme_device_error_log_entries_rate_entries_persec_average"), "{{device}}")], "ops", min=0), 6)
    g.add(ts("Unsafe shutdowns", [q(nv("netdata_nvme_device_unsafe_shutdowns_count_shutdowns_average"), "{{device}}")], "short", min=0), 6)
    g.add(ts("Data transferred", [q(nv("netdata_nvme_device_io_transferred_count_bytes_average"), "{{device}} {{dimension}}")], "bytes", min=0), 6)
    g.add(state_table("Critical warnings", f"netdata_nvme_device_critical_warnings_state_state_average{f}", "device", "nvme" + D + "nvme_device_critical_warnings_state_(.*)", "device", {"none": "green"}, desc="Any row other than none needs attention"), 24, 6)

    g.row("NFS server")
    g.add(ts("NFS I/O", [q(f"netdata_nfsd_io_kilobytes_persec_average{f}", "{{dimension}}")], "KBs", min=0), 8)
    g.add(ts("RPC calls", [q(f"netdata_nfsd_rpc_calls_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(ts("Read cache", [q(f"netdata_nfsd_readcache_reads_persec_average{f}", "{{dimension}}")], "ops", min=0, stack=True), 8)
    g.add(ts("Threads", [q(f"netdata_nfsd_threads_threads_average{f}", "threads")], "short", min=0), 6)
    g.add(ts("Network packets", [q(f"netdata_nfsd_net_packets_persec_average{f}", "{{dimension}}")], "pps", min=0), 6)
    g.add(ts("Stale file handles", [q(f"netdata_nfsd_filehandles_handles_persec_average{f}", "stale")], "ops", min=0), 6)
    g.add(ts("Top NFSv4 operations", [q(f"topk(8, netdata_nfsd_proc4ops_operations_persec_average{f})", "{{dimension}}")], "ops", min=0), 6)

    g.row("Uplink sharing (QoS)")
    g.add(stat("Seeding throttled", [q(f'(max_over_time(netdata_tc_qos_dropped_packets_persec_average{{{N}, dimension="bulk"}}[5m]) > bool 0) or vector(0)')], "short", mappings=mapping({0: ("no", "green"), 1: ("yes", "orange")}), desc="Bulk class dropping packets in the last 5 minutes means the private network is taking the link"), 4, 4)
    g.add(stat("Private share of uplink", [q(f'100 * sum(netdata_tc_qos_kilobits_persec_average{{{N}, dimension="private"}}) / clamp_min(sum(netdata_tc_qos_kilobits_persec_average{{{N}, dimension=~"private|bulk"}}), 1)')], "percent", decimals=0), 4, 4)
    g.add(ts("Uplink by class", [q(f'netdata_tc_qos_kilobits_persec_average{{{N}, dimension=~"private|bulk"}} / 1000', "{{dimension}}")], "Mbits", min=0, stack=True, desc="private is VLAN 4000 to neoxetflix (NFS), bulk is everything else, mostly seeding"), 16, 8)
    g.add(ts("Bulk class drops", [q(f'netdata_tc_qos_dropped_packets_persec_average{{{N}, dimension="bulk"}}', "dropped")], "pps", min=0), 12, 6)
    g.add(ts("Sent: VLAN vs total", [q(f'abs(netdata_net_net_kilobits_persec_average{{{N}, chart="net.enp7s0.4000", dimension="sent"}}) / 1000', "vlan 4000"), q(f'abs(netdata_net_net_kilobits_persec_average{{{N}, chart="net.enp7s0", dimension="sent"}}) / 1000', "enp7s0 total")], "Mbits", min=0, desc="Works without the shaper, from the interface counters"), 12, 6)

    g.row("Disks and filesystems")
    dev = lambda metric: lr(f"{metric}{f}", "device", "disk[a-z_]*" + D + "(.*)")
    g.add(bargauge("Filesystem usage", [q(fs_pct(f", {N}", by="family"), "{{family}}")], "percent", 100, PCT_THRESHOLDS), 8)
    g.add(ts("Disk I/O", [q(dev("netdata_disk_io_KiB_persec_average"), "{{device}} {{dimension}}")], "KiBs", min=0), 8)
    g.add(ts("Disk utilization", [q(dev("netdata_disk_util___of_time_working_average"), "{{device}}")], "percent", min=0, max=100), 8)
    g.add(ts("Disk latency (await)", [q(dev("netdata_disk_await_milliseconds_operation_average"), "{{device}} {{dimension}}")], "ms", min=0), 12)
    g.add(ts("I/O pressure", [q(f"netdata_system_io_some_pressure_percentage_average{f}", "some {{dimension}}"), q(f"netdata_system_io_full_pressure_percentage_average{f}", "full {{dimension}}")], "percent", min=0), 12)
    node_var = var_query("node", "label_values(netdata_system_uptime_seconds_average, instance)", "Host", default="xetorage")
    return dashboard("storage", "Storage", g, [node_var], refresh="1m", description="ZFS, RAID, SMART, NVMe and NFS. Defaults to xetorage, where the pool lives")


def proxy():
    g = Grid()
    f = f"{{{N}}}"
    g.row("WireGuard")
    g.add(stat("Peers", [q(f"netdata_wireguard_device_peers_peers_average{f}")], "short", thresholds("red", (1, "green"))), 3, 4)
    g.add(stat("Last handshake", [q(f"min(netdata_wireguard_peer_latest_handshake_ago_seconds_average{f})")], "dtdurations", thresholds("green", (180, "yellow"), (600, "red")), decimals=0, desc="Handshakes happen at least every two minutes while traffic flows"), 3, 4)
    g.add(stat("Tunnel traffic", [q(f'netdata_wireguard_device_network_io_B_persec_average{{{N}, dimension="receive"}}', "receive"), q(f'netdata_wireguard_device_network_io_B_persec_average{{{N}, dimension="transmit"}}', "transmit")], "Bps", decimals=1, text_mode="value_and_name", graph="area"), 6, 4)
    g.add(stat("Hysteria", [q(f'netdata_systemd_service_unit_state_state_average{{{N}, chart="systemdunits_local.systemd_service_unit_state_hysteria-server", dimension="active"}}')], mappings=mapping({"1": ("active", "green"), "0": ("inactive", "red")}), thresholds_=thresholds("red", (1, "green"))), 3, 4)
    g.add(stat("Conntrack entries", [q(f"netdata_netfilter_conntrack_sockets_active_connections_average{f}")], "short"), 3, 4)
    g.add(stat("Banned IPs", [q(f"sum(netdata_fail2ban_jail_banned_ips_addresses_average{f})")], "short"), 3, 4)
    g.add(stat("Reboot required", [q(f'netdata_system_post_update_reboot_status_status_average{{{N}, dimension="required"}}')], mappings=mapping({"0": ("no", "green"), "1": ("yes", "yellow")}), thresholds_=ZERO_YELLOW), 3, 4)
    g.add(ts("Tunnel traffic", [q(f'netdata_wireguard_device_network_io_B_persec_average{{{N}, dimension="receive"}}', "receive"), q(f'-netdata_wireguard_device_network_io_B_persec_average{{{N}, dimension="transmit"}}', "transmit")], "Bps", desc="Transmit is drawn negative"))
    peer = lambda metric: lr(f"{metric}{f}", "peer", "wireguard" + D + "peer_[a-z_]+_wg0_(.{8}).*")
    g.add(ts("Handshake age by peer", [q(peer("netdata_wireguard_peer_latest_handshake_ago_seconds_average"), "{{peer}}")], "s", min=0, thresholds_=thresholds("green", (180, "red"))))
    g.add(ts("Peer traffic", [q(peer("netdata_wireguard_peer_network_io_B_persec_average"), "{{peer}} {{dimension}}")], "Bps", min=0))
    g.add(ts("Plex side (plex container on neoxetflix)", [q(f'sum(netdata_cgroup_net_net_kilobits_persec_average{{chart=~"cgroup_plex{D}net_eth.*", dimension="received"}})', "received"), q(f'-sum(netdata_cgroup_net_net_kilobits_persec_average{{chart=~"cgroup_plex{D}net_eth.*", dimension="sent"}})', "sent")], "Kbits", desc="Sent is drawn negative"))

    g.row("Network")
    g.add(ts("eth0 traffic", [q(f'netdata_net_net_kilobits_persec_average{{{N}, chart="net.eth0"}}', "{{dimension}}")], "Kbits", min=0), 8)
    g.add(ts("wg0 traffic", [q(f'netdata_net_net_kilobits_persec_average{{{N}, chart="net.wg0"}}', "{{dimension}}")], "Kbits", min=0), 8)
    g.add(ts("Packets", [q(f'netdata_net_packets_packets_persec_average{{{N}, chart=~"net_packets{D}(eth0|wg0)"}}', "{{family}} {{dimension}}")], "pps", min=0), 8)
    g.add(ts("Drops and errors", [q(f'netdata_net_drops_drops_persec_average{{{N}, chart=~"net_drops{D}(eth0|wg0)"}}', "{{family}} drops {{dimension}}"), q(f'netdata_net_errors_errors_persec_average{{{N}, chart=~"net_errors{D}(eth0|wg0)"}}', "{{family}} errors {{dimension}}")], "pps", min=0), 8)
    g.add(ts("Conntrack", [q(f"netdata_netfilter_conntrack_sockets_active_connections_average{f}", "entries"), q(f"netdata_netfilter_conntrack_new_connections_persec_average{f}", "new {{dimension}}")], "short", min=0), 8)
    g.add(ts("Conntrack errors", [q(f"netdata_netfilter_conntrack_errors_events_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(ts("TCP", [q(f"netdata_ip_tcpsock_active_connections_average{f}", "established"), q(f"netdata_ip_tcpopens_connections_persec_average{f}", "opens {{dimension}}")], "short", min=0), 8)
    g.add(ts("TCP handshake", [q(f"netdata_ip_tcphandshake_events_persec_average{f}", "{{dimension}}")], "ops", min=0), 8)
    g.add(ts("fail2ban", [q(f"sum(netdata_fail2ban_jail_banned_ips_addresses_average{f})", "banned IPs"), q(f"sum(netdata_fail2ban_jail_active_failures_failures_average{f})", "active failures")], "short", min=0), 8)

    g.row("Host")
    g.add(ts("CPU", [q(f'netdata_system_cpu_percentage_average{{{N}, dimension!="idle"}}', "{{dimension}}")], "percent", stack=True, min=0, max=100), 8)
    g.add(ts("Memory", [q(f"netdata_system_ram_MiB_average{f}", "{{dimension}}")], "mbytes", stack=True, min=0), 8)
    g.add(ts("Load", [q(f"netdata_system_load_load_average{f}", "{{dimension}}")], "short", min=0), 8)
    g.add(bargauge("Filesystem usage", [q(fs_pct(f", {N}", by="family"), "{{family}}")], "percent", 100, PCT_THRESHOLDS), 8)
    g.add(systemd_units_table(N), 16, 8)
    node_var = var_query("node", "label_values(netdata_wireguard_device_peers_peers_average, instance)", "Host")
    return dashboard("proxy", "Proxy", g, [node_var], description="plex-proxy on Netcup: the WireGuard tunnel Plex is published through, Hysteria and the host itself")


def observability():
    g = Grid()
    g.row("Overview")
    g.add(stat("Active series", [q('vm_cache_entries{type="storage/hour_metric_ids"}')], "short", decimals=0), 3, 4)
    g.add(stat("Samples/s", [q(f"sum({rate('vm_rows_inserted_total')})")], "short", decimals=0, graph="area"), 3, 4)
    g.add(stat("Metrics on disk", [q("sum(vm_data_size_bytes)")], "bytes", decimals=1), 3, 4)
    g.add(stat("Metrics free disk", [q("min(vm_free_disk_space_bytes)")], "bytes", thresholds("red", (10737418240, "yellow"), (53687091200, "green")), decimals=1), 3, 4)
    g.add(stat("Log lines/s", [q(f"sum({rate('vl_rows_ingested_total')})")], "short", decimals=1, graph="area"), 3, 4)
    g.add(stat("Logs on disk", [q("sum(vl_data_size_bytes)")], "bytes", decimals=1), 3, 4)
    g.add(stat("Logs free disk", [q("min(vl_free_disk_space_bytes)")], "bytes", thresholds("red", (10737418240, "yellow"), (53687091200, "green")), decimals=1), 3, 4)
    g.add(stat("Active alerts", [q('sum(alertmanager_alerts{state="active"})')], "short", ZERO_RED), 3, 4)
    g.add(
        table(
            "Scrape targets",
            [q("up", instant=True, table=True), q("scrape_duration_seconds", instant=True, table=True), q("scrape_samples_scraped", instant=True, table=True)],
            [{"id": "merge", "options": {}}, organize(("Time", "__name__", "host"), {"Value #A": "state", "Value #B": "scrape duration", "Value #C": "samples"}, ["job", "instance", "node", "state", "scrape duration", "samples"])],
            [override("state", {"mappings": UP_MAP, "custom.cellOptions": {"type": "color-background"}}), override("scrape duration", {"unit": "s", "decimals": 3}), override("samples", {"unit": "short", "decimals": 0})],
            sort=("state", False),
        ),
        12,
        12,
    )
    hc = lambda metric: lr(f"{metric}", "check", "httpcheck_(.*)" + D + ".*")
    g.add(
        table(
            "Netdata HTTP checks",
            [q(hc("netdata_httpcheck_status_boolean_average == 1"), instant=True, table=True), q(hc("netdata_httpcheck_response_time_ms_average"), instant=True, table=True)],
            [{"id": "merge", "options": {}}, organize(("Time", "__name__", "chart", "family", "Value #A", "Value #B", "job"), {"dimension": "state", "Value #B": "response time"}, ["instance", "check", "dimension"])],
            [override("state", {"mappings": mapping({"success": ("success", "green"), "timeout": ("timeout", "red"), "no_connection": ("no_connection", "red"), "bad_status": ("bad_status", "red"), "bad_content": ("bad_content", "red"), "bad_header": ("bad_header", "red"), "redirect": ("redirect", "yellow")}), "custom.cellOptions": {"type": "color-background"}})],
        ),
        6,
        12,
    )
    g.add(ts("Netdata export lag", [q("max by (instance)(lag(netdata_system_uptime_seconds_average[30m]))", "{{instance}}")], "s", min=0, thresholds_=thresholds("green", (120, "red"))), 6, 6)
    g.add(ts("Netdata agent CPU", [q('sum by (instance)(netdata_app_cpu_utilization_percentage_average{chart="app.netdata_cpu_utilization"})', "{{instance}}")], "percent", min=0), 6, 6)

    g.row("VictoriaMetrics")
    g.add(ts("Rows inserted by protocol", [q(f"sum by (type)({rate('vm_rows_inserted_total')}) > 0", "{{type}}")], "short", min=0, stack=True), 8)
    g.add(ts("New series (churn)", [q(rate("vm_new_timeseries_created_total"), "new series/s")], "short", min=0), 8)
    g.add(ts("Slow inserts and queries", [q(rate("vm_slow_row_inserts_total"), "slow row inserts"), q(rate("vm_slow_per_day_index_inserts_total"), "slow index inserts"), q(rate("vm_slow_queries_total"), "slow queries")], "ops", min=0), 8)
    g.add(ts("Data size by type", [q("vm_data_size_bytes", "{{type}}")], "bytes", min=0, stack=True), 8)
    g.add(ts("Stored rows", [q('sum(vm_rows{type=~"storage/.*"})', "rows")], "short", min=0), 8)
    g.add(ts("HTTP errors", [q(f"sum by (path)({rate('vm_http_request_errors_total')}) > 0", "{{path}}")], "ops", min=0), 8)
    g.add(ts("Process", [q('process_resident_memory_bytes{job="victoriametrics"}', "memory"), q(f"{rate('process_cpu_seconds_total{job=\"victoriametrics\"}')} * 100", "cpu %")], "bytes", min=0, overrides=[override("cpu %", {"unit": "percent", "custom.axisPlacement": "right"})]), 8)
    g.add(ts("Concurrent inserts", [q("vm_concurrent_insert_current", "current"), q("vm_concurrent_insert_capacity", "capacity")], "short", min=0), 8)
    g.add(ts("Active merges", [q("sum by (type)(vm_active_merges)", "{{type}}")], "short", min=0), 8)

    g.row("VictoriaLogs")
    g.add(ts("Rows ingested", [q(f"sum by (type)({rate('vl_rows_ingested_total')})", "{{type}}")], "short", min=0, stack=True), 8)
    g.add(ts("Bytes ingested", [q(rate("vl_bytes_ingested_total"), "bytes/s")], "Bps", min=0), 8)
    g.add(ts("Dropped and skipped", [q(rate("vl_rows_dropped_total"), "dropped rows"), q(rate("vl_too_long_lines_skipped_total"), "too long lines"), q(rate("vl_errors_total"), "errors")], "ops", min=0), 8)
    g.add(ts("Storage size", [q("vl_data_size_bytes", "on disk"), q("vl_compressed_data_size_bytes", "compressed"), q("vl_uncompressed_data_size_bytes", "uncompressed")], "bytes", min=0), 8)
    g.add(ts("Stored rows and streams", [q("vl_storage_rows", "rows"), q(rate("vl_streams_created_total"), "streams created/s")], "short", min=0, overrides=[override("streams created/s", {"custom.axisPlacement": "right"})]), 8)
    g.add(ts("Queries", [q(f"sum by (path)({rate('vl_http_requests_total{path=~\"/select/.*\"}')})", "{{path}}"), q(rate("vl_slow_queries_total"), "slow queries")], "reqps", min=0), 8)
    g.add(ts("Query memory", [q("vl_query_memory_usage_bytes", "in use"), q("vl_query_memory_limit_bytes", "limit")], "bytes", min=0), 8)
    g.add(ts("HTTP errors", [q(f"sum by (path)({rate('vl_http_errors_total')}) > 0", "{{path}}")], "ops", min=0), 8)
    g.add(ts("Process", [q('process_resident_memory_bytes{job="victorialogs"}', "memory"), q(f"{rate('process_cpu_seconds_total{job=\"victorialogs\"}')} * 100", "cpu %")], "bytes", min=0, overrides=[override("cpu %", {"unit": "percent", "custom.axisPlacement": "right"})]), 8)

    g.row("Alloy")
    g.add(stat("Config loaded", [q("min by (node)(alloy_config_last_load_successful)", "{{node}}")], mappings=OK_MAP, thresholds_=thresholds("red", (1, "green")), text_mode="value_and_name"), 8, 4)
    g.add(stat("Running components", [q("alloy_component_controller_running_components", "{{node}}")], "short", text_mode="value_and_name"), 8, 4)
    g.add(stat("Remote write lag", [q("max by (node)(prometheus_remote_storage_highest_timestamp_in_seconds) - max by (node)(prometheus_remote_storage_queue_highest_sent_timestamp_seconds)", "{{node}}")], "s", thresholds("green", (60, "yellow"), (300, "red")), decimals=0, text_mode="value_and_name"), 8, 4)
    g.add(ts("Metric samples sent", [q(f"sum by (node)({rate('prometheus_remote_storage_samples_total')})", "{{node}}")], "short", min=0), 8)
    g.add(ts("Metric samples failed / retried / dropped", [q(f"sum by (node)({rate('prometheus_remote_storage_samples_failed_total')})", "{{node}} failed"), q(f"sum by (node)({rate('prometheus_remote_storage_samples_retried_total')})", "{{node}} retried"), q(f"sum by (node)({rate('prometheus_remote_storage_samples_dropped_total')})", "{{node}} dropped")], "ops", min=0), 8)
    g.add(ts("Pending samples", [q("sum by (node)(prometheus_remote_storage_samples_pending)", "{{node}}")], "short", min=0), 8)
    g.add(ts("Log entries sent", [q(f"sum by (node)({rate('loki_write_sent_entries_total')})", "{{node}}")], "short", min=0), 8)
    g.add(ts("Log entries dropped and retries", [q(f"sum by (node)({rate('loki_write_dropped_entries_total')})", "{{node}} dropped"), q(f"sum by (node)({rate('loki_write_batch_retries_total')})", "{{node}} retries")], "ops", min=0), 8)
    g.add(ts("Log sources", [q(f"sum by (node)({rate('loki_source_journal_target_lines_total')})", "{{node}} journal"), q(f"sum by (node)({rate('loki_source_docker_target_entries_total')})", "{{node}} docker"), q(f"sum by (node)({rate('loki_source_docker_target_parsing_errors_total')})", "{{node}} docker parse errors")], "short", min=0), 8)
    g.add(ts("Log write latency p95", [q(f"histogram_quantile(0.95, sum by (le, node)({rate('loki_write_request_duration_seconds_bucket')}))", "{{node}}")], "s", min=0), 8)
    g.add(ts("Log propagation latency p95", [q(f"histogram_quantile(0.95, sum by (le, node)({rate('loki_write_entry_propagation_latency_seconds_bucket')}))", "{{node}}")], "s", min=0), 8)
    g.add(ts("Alloy process", [q("alloy_resources_process_resident_memory_bytes", "{{node}} memory"), q(f"{rate('alloy_resources_process_cpu_seconds_total')} * 100", "{{node}} cpu %")], "bytes", min=0, overrides=[override("/cpu %/", {"unit": "percent", "custom.axisPlacement": "right"}, "byRegexp")]), 8)

    g.row("Alerting")
    g.add(stat("vmalert firing", [q("sum(vmalert_alerts_firing)")], "short", ZERO_RED), 3, 4)
    g.add(stat("vmalert pending", [q("sum(vmalert_alerts_pending)")], "short", ZERO_YELLOW), 3, 4)
    g.add(stat("vmalert rules config", [q("vmalert_config_last_reload_successful")], mappings=OK_MAP, thresholds_=thresholds("red", (1, "green"))), 3, 4)
    g.add(stat("Alertmanager config", [q("alertmanager_config_last_reload_successful")], mappings=OK_MAP, thresholds_=thresholds("red", (1, "green"))), 3, 4)
    g.add(stat("Alerts received/h", [q("sum(increase(alertmanager_alerts_received_total[1h]))")], "short", decimals=0), 3, 4)
    g.add(stat("Notifications/h", [q("sum(increase(alertmanager_notifications_total[1h]))")], "short", decimals=0), 3, 4)
    g.add(stat("Notification failures/h", [q("sum(increase(alertmanager_notifications_failed_total[1h])) or vector(0)")], "short", ZERO_RED, decimals=0), 3, 4)
    g.add(stat("Invalid alerts/h", [q("sum(increase(alertmanager_alerts_invalid_total[1h])) or vector(0)")], "short", ZERO_YELLOW, decimals=0, desc="Alerts Alertmanager rejected, for example malformed payloads from the Netdata custom sender"), 3, 4)
    g.add(ts("Alertmanager alerts by state", [q("alertmanager_alerts", "{{state}}")], "short", min=0), 8)
    g.add(ts("Alerts received", [q(f"sum by (status)({rate('alertmanager_alerts_received_total')})", "{{status}}")], "ops", min=0), 8)
    g.add(ts("Notifications by integration", [q(f"sum by (integration)({rate('alertmanager_notifications_total')}) > 0", "{{integration}}"), q(f"sum by (integration)({rate('alertmanager_notifications_failed_total')}) > 0", "{{integration}} failed")], "ops", min=0), 8)
    g.add(ts("vmalert alerts", [q("sum(vmalert_alerts_firing)", "firing"), q("sum(vmalert_alerts_pending)", "pending")], "short", min=0), 8)
    g.add(ts("vmalert errors", [q(f"sum({rate('vmalert_alerting_rules_errors_total')})", "rule errors"), q(f"sum({rate('vmalert_execution_errors_total')})", "execution errors"), q(f"sum({rate('vmalert_alerts_send_errors_total')})", "send errors"), q(f"sum({rate('vmalert_remotewrite_errors_total')})", "remote write errors")], "ops", min=0), 8)
    g.add(ts("vmalert iteration duration", [q(f"{rate('vmalert_iteration_duration_seconds_sum')} / {rate('vmalert_iteration_duration_seconds_count')}", "{{group}}")], "s", min=0), 8)

    g.row("Grafana")
    g.add(ts("HTTP requests by status", [q(f"sum by (status_code)({rate('grafana_http_request_duration_seconds_count')})", "{{status_code}}")], "reqps", min=0, stack=True), 8)
    g.add(ts("Users and dashboards", [q("grafana_stat_active_users", "active users"), q("grafana_stat_totals_dashboard", "dashboards")], "short", min=0), 8)
    g.add(ts("Process", [q('process_resident_memory_bytes{job="grafana"}', "memory"), q(f"{rate('process_cpu_seconds_total{job=\"grafana\"}')} * 100", "cpu %")], "bytes", min=0, overrides=[override("cpu %", {"unit": "percent", "custom.axisPlacement": "right"})]), 8)
    return dashboard("observability", "Observability stack", g, description="VictoriaMetrics, VictoriaLogs, Alloy, vmalert, Alertmanager, Netdata and Grafana health")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for d in (overview(), host(), containers(), logs_dashboard(), traefik(), media(), storage(), proxy(), observability()):
        (OUT / f"{d['uid']}.json").write_text(json.dumps(d, indent=2, sort_keys=True) + "\n")
        print(d["uid"], len(d["panels"]))


if __name__ == "__main__":
    main()
