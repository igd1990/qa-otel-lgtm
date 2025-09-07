import os, time, random, logging
from fastapi import FastAPI
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import PlainTextResponse

# ----- Prometheus metrics -----
REQS = Counter("http_requests_total", "Total HTTP requests", ["path", "method", "status"])
LAT = Histogram("request_latency_seconds", "Request latency seconds", buckets=[0.01,0.02,0.05,0.1,0.2,0.5,1,2,5])

# ----- OpenTelemetry tracing + logs -----
from opentelemetry import trace, _logs
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor

service_name = "fastapi-demo"
env = os.getenv("ENV", "local")
endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT","http://localhost:4317").replace("http://","").replace("https://","")

resource = Resource.create({
    "service.name": service_name,
    "service.version": "1.0.0",
    "env": env
})

# Traces
tp = TracerProvider(resource=resource)
tp.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
trace.set_tracer_provider(tp)
tracer = trace.get_tracer(__name__)

# Logs
lp = LoggerProvider(resource=resource)
lp.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter(endpoint=endpoint)))
_logs.set_logger_provider(lp)
LoggingInstrumentor().instrument(set_logging_format=True)

app = FastAPI()
FastAPIInstrumentor.instrument_app(app, tracer_provider=tp)

@app.get("/metrics")
def metrics():
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/healthz")
def health():
    REQS.labels("/healthz","GET","200").inc()
    return {"ok": True}

@app.get("/work")
def do_work():
    start = time.time()
    delay = random.choice([0.005, 0.01, 0.02, 0.05, 0.2, 0.5])
    time.sleep(delay)
    if random.random() < 0.05:
        status = "500"
        logging.getLogger("app").error("work_failed", extra={"delay": delay})
        REQS.labels("/work","GET",status).inc()
        LAT.observe(time.time()-start)
        return PlainTextResponse("error", status_code=500)
    status = "200"
    logging.getLogger("app").info("work_ok", extra={"delay": delay})
    REQS.labels("/work","GET",status).inc()
    LAT.observe(time.time()-start)
    return {"delay": delay}
