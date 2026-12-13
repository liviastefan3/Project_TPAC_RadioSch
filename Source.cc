#include "Source.h"

Define_Module(Source);

Source::Source()
{
    sendMessageEvent = nullptr;
}

Source::~Source()
{
    cancelAndDelete(sendMessageEvent);
}

void Source::initialize()
{
    generated = 0;
    nrPackets = par("nrPackets").intValue();
    packetLength = par("packetLength").intValue();
    simDuration = par("simDuration").doubleValueInUnit("s");
    double netwLoad = par("networkLoad").doubleValue();

    // Parametrii sistemului radio ii citim de la scheduler, ca sa nu-i
    // scriem de doua ori in omnetpp.ini.
    // Ierarhia este: RadioSch2 -> user[i] -> generator (acest modul)
    cModule *user = getParentModule();
    int nrUsers = user->getVectorSize();
    cModule *scheduler = getModuleByPath("^.^.scheduler");
    int nrOfChannels = scheduler->par("nrChannels").intValue();
    double schedulingCycle = scheduler->par("schedulingPeriod").doubleValueInUnit("s"); // in secunde

    /*
     * netwload       = data_generated / transfer_rate
     * data_generated = nrUsers * nrPackets * packetLength / sendingTime
     * transfer_rate  = nrOfChannels / schedulingCycle
     *
     * => sendingTime = (nrUsers * nrPackets * packetLength * schedulingCycle)
     *                  / (netwload * nrOfChannels)
     */
    sendingTime = (nrUsers * nrPackets * packetLength * schedulingCycle) / (netwLoad * nrOfChannels);

    EV << "Source of user[" << user->getIndex() << "]: load=" << netwLoad
       << " sendingTime=" << sendingTime * 1000 << " ms" << endl;

    // primul pachet se genereaza la momentul 0
    sendMessageEvent = new cMessage("sendMessageEvent");
    scheduleAt(simTime(), sendMessageEvent);
}

void Source::handleMessage(cMessage *msg)
{
    ASSERT(msg == sendMessageEvent);

    // oprirea simularii: dupa simDuration secunde de timp simulat
    if (simTime() >= simDuration) {
        endSimulation();
        return;
    }

    for (int j = 0; j < nrPackets; j++) {
        cMessage *job = new cMessage("job");
        // momentul crearii (msg->getCreationTime()) este retinut automat
        job->addPar("packetLength") = packetLength;
        send(job, "txPackets");
        generated++;
    }

    // urmatoarea generare: timp exponential cu media sendingTime
    scheduleAt(simTime() + exponential(sendingTime), sendMessageEvent);
}

void Source::finish()
{
    recordScalar("generatedPackets", generated);
    recordScalar("networkLoad", par("networkLoad").doubleValue());
}
