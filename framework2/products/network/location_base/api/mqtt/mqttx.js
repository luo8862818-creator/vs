/**
* @description: default script
* @param {any} value - Payload
* @param {string} msgType - Message type, value is 'received' or 'publish'
* @param {number} index - Index of the message, valid only when script is used in the publish message and timed message is enabled
* @return {any} - Payload after script processing
*/
function handlePayload(value, msgType, index) {
    const bsmacs = ['48:51:ab:05:00:16', '48:51:ab:01:01:a6'];
    const bsmac = bsmacs[1];

    // condition
    let c1 = (value.bsmac === bsmac);
    let c2 = ((value.result === 1) && value.bsmac === bsmac);
    let c3 = ((value.result === 1 || value.num >= 0) && value.bsmac === bsmac);

    let ret = '';
    if (c1) {
        ret = JSON.stringify(value, null, 2);
    }
    return ret;
}

execute(handlePayload);
