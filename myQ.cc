#include "myQ.h"

Define_Module(MyQ);

void MyQ::initialize()
{
    queue.setName("queue");
    qlenSignal = registerSignal("qlen");
    emit(qlenSignal, 0L);
}

void MyQ::handleMessage(cMessage *msg)
{
    if (msg->arrivedOn("rxPackets")) {
        // pachet nou de la generator: doar il punem in coada
        queue.insert(msg);
    }
    else if (msg->arrivedOn("rxScheduling")) {
        // comanda de la scheduler: cate blocuri (pachete) avem voie sa trimitem
        int nrOfRadioBlocks = (int)msg->par("nrBlocks").longValue();
        delete msg;

        // trimitem cel mult nrOfRadioBlocks pachete (1 pachet = 1 canal radio)
        for (int j = 0; j < nrOfRadioBlocks && !queue.isEmpty(); j++) {
            cMessage *pkt = (cMessage *)queue.pop();
            send(pkt, "txPackets");
            sentToSink++;
        }
    }
    else {
        throw cRuntimeError("Mesaj neasteptat pe poarta %s", msg->getArrivalGate()->getFullName());
    }

    emit(qlenSignal, (long)queue.getLength());
    sendQueueInfo();
}

// Trimite scheduler-ului lungimea actuala a cozii.
void MyQ::sendQueueInfo()
{
    long ql = queue.getLength();
    cMessage *qInfo = new cMessage("qInfo");
    qInfo->addPar("ql_info") = ql;

    EV << "ql[" << getParentModule()->getIndex() << "] = " << ql << endl;
    send(qInfo, "txInfo");
}

// La sfarsit scriem bilantul cozii: pachete plecate si pachete neservite.
void MyQ::finish()
{
    recordScalar("sentToSink", sentToSink);
    recordScalar("queueRemaining", queue.getLength());
}
