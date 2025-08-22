import json
import azure.functions as func

def get_response_ok(data, columns):

    response_data = {
        "success": True,
        "columns": columns,
        "data": data
    }

    return func.HttpResponse(
        json.dumps(response_data),
        status_code=200,
        headers={"Content-Type": "application/json"},
    )


def get_response_bad_request(error_msg): 
    return func.HttpResponse(
        json.dumps({"success": False, "columns": None, "data": None, "msg": error_msg}),
        status_code=400,
        headers={"Content-Type": "application/json"},
    )


def get_error_message(tuple_query_params):
    msg = ''
    for query_param, flag_param in tuple_query_params:
        if flag_param:
            if msg != '':
                msg += ', '
            msg += f'query param {query_param} is missing'

    return msg


def validate_query_params(params_data):
    flag_list = [param[1] == None or param[1] == "" for param in params_data]
    if any(flag_list):
        list_query_params = [(param[0], flag) for param, flag in zip(params_data, flag_list)]
        error_msg = get_error_message(list_query_params)

        return get_response_bad_request(error_msg)
        

def validate_data(data):
    if type(data) == dict and 'error' in data:
        return get_response_bad_request(data['error'])