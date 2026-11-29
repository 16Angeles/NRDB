function add_timestamp(tag, timestamp, record)
    record["@timestamp"] = record["time"]
    return 1, timestamp, record
end