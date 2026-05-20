const OT = {
    transformOp(opA, opB) {
        if (opA.type === 'insert' && opB.type === 'insert') {
            if (opA.position <= opB.position) {
                return {
                    type: opB.type,
                    position: opB.position + opA.text.length,
                    text: opB.text
                };
            }
            return { ...opB };
        } else if (opA.type === 'insert' && opB.type === 'delete') {
            if (opA.position <= opB.position) {
                return {
                    type: opB.type,
                    position: opB.position + opA.text.length,
                    length: opB.length
                };
            } else if (opA.position >= opB.position + opB.length) {
                return { ...opB };
            } else {
                return {
                    type: opB.type,
                    position: opB.position,
                    length: opB.length + opA.text.length
                };
            }
        } else if (opA.type === 'delete' && opB.type === 'insert') {
            if (opA.position >= opB.position) {
                return { ...opB };
            } else if (opA.position + opA.length <= opB.position) {
                return {
                    type: opB.type,
                    position: opB.position - opA.length,
                    text: opB.text
                };
            } else {
                return {
                    type: opB.type,
                    position: opA.position,
                    text: opB.text
                };
            }
        } else if (opA.type === 'delete' && opB.type === 'delete') {
            const aStart = opA.position;
            const aEnd = opA.position + opA.length;
            const aLen = opA.length;
            const bStart = opB.position;
            const bEnd = opB.position + opB.length;

            if (aEnd <= bStart) {
                return {
                    type: opB.type,
                    position: bStart - aLen,
                    length: opB.length
                };
            } else if (bEnd <= aStart) {
                return { ...opB };
            } else {
                if (bStart <= aStart) {
                    if (bEnd <= aEnd) {
                        return {
                            type: opB.type,
                            position: bStart,
                            length: aStart - bStart
                        };
                    } else {
                        return {
                            type: opB.type,
                            position: bStart,
                            length: bEnd - bStart - aLen
                        };
                    }
                } else {
                    if (bEnd <= aEnd) {
                        return {
                            type: opB.type,
                            position: aStart,
                            length: 0
                        };
                    } else {
                        return {
                            type: opB.type,
                            position: aStart,
                            length: bEnd - aEnd
                        };
                    }
                }
            }
        }
        return { ...opB };
    },

    transformCursor(cursor, op) {
        if (op.type === 'insert') {
            if (cursor.position >= op.position) {
                return {
                    ...cursor,
                    position: cursor.position + op.text.length
                };
            }
        } else if (op.type === 'delete') {
            if (cursor.position >= op.position + op.length) {
                return {
                    ...cursor,
                    position: cursor.position - op.length
                };
            } else if (cursor.position > op.position && cursor.position < op.position + op.length) {
                return {
                    ...cursor,
                    position: op.position
                };
            }
        }
        return { ...cursor };
    },

    applyOp(content, op) {
        if (op.type === 'insert') {
            return content.slice(0, op.position) + op.text + content.slice(op.position);
        } else if (op.type === 'delete') {
            return content.slice(0, op.position) + content.slice(op.position + op.length);
        }
        return content;
    },

    invertOp(op, content) {
        if (op.type === 'insert') {
            return {
                type: 'delete',
                position: op.position,
                length: op.text.length
            };
        } else if (op.type === 'delete') {
            return {
                type: 'insert',
                position: op.position,
                text: content.slice(op.position, op.position + op.length)
            };
        }
        return null;
    },

    createInsert(position, text) {
        return {
            type: 'insert',
            position: position,
            text: text
        };
    },

    createDelete(position, length) {
        return {
            type: 'delete',
            position: position,
            length: length
        };
    },

    composeOps(ops) {
        let content = '';
        for (const op of ops) {
            content = this.applyOp(content, op);
        }
        return content;
    },

    transformOps(opsToTransform, againstOps) {
        let result = opsToTransform.map(op => ({ ...op }));
        for (const againstOp of againstOps) {
            result = result.map(op => this.transformOp(againstOp, op));
        }
        return result;
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = OT;
}
