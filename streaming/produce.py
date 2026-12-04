import os,json,argparse
from confluent_kafka import Producer
from inference.live import Window

def main():
    p=argparse.ArgumentParser();p.add_argument('file');args=p.parse_args();producer=Producer({'bootstrap.servers':os.getenv('KAFKA_BOOTSTRAP','localhost:29092'),'enable.idempotence':True});errors=[]
    with open(args.file) as f:
        for line in f:
            w=Window.model_validate_json(line);producer.produce('aegis.telemetry',key=w.stream,value=w.model_dump_json(),on_delivery=lambda err,msg:errors.append(err) if err else None);producer.poll(0)
    if producer.flush(30) or errors:raise SystemExit('Delivery failed')
if __name__=='__main__':main()
