from db.database import init_db
from core.requests import get_time, db_size, create_request, get_request, list_requests, cancel_request, set_status
from config import Config


if __name__ == "__main__":

    init_db()
    actual_time = get_time()
    print("get_time() -> ", actual_time)

    dbsize = db_size()
    print("db_size() -> ", dbsize)

    '''
    for f in range(0,10):
        created = create_request({
            "lcon_name": f"Jane Doe {f}",
            "phone_number": f"+15551234567{f}",
            "address": f"123-{f} Main St, Springfield",
            "template_id": "install_confirmation",
            "message_type": "sms",
            #"max_attempts": 3,
            #"retry_interval_hours": 24,
            # "immediate": True,  # uncomment to send via Twilio right away
        })
        print("create_request() -> ", created)

    '''

    #check = get_request({"id": 1000})
    #print("get_request(1000) -> ", check)
    print('------------')
    check = get_request({"id": 40})
    print("get_request(40) -> ", check)
    print('------------')
    lista = list_requests({'status': 'CANCELLED'})
    print("list_requests() -> ", lista)
    print(len(lista.get("data")))

    #cancel = cancel_request({"id": 40})
    #print("cancel_request(40) -> ", cancel)

    revive = set_status({
        "id": 40,
        "status": 'CALLBACK',
        "forced": True,
    })
    print("set_status(40,QUEUED) -> ", revive)


