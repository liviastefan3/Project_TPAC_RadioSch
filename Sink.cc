#include "Sink.h"
#include <algorithm>

Define_Module(Sink);

Sink::~Sink()
{
    for (auto v : lifetimeVec)
        delete v;
}

void Sink::initialize()
{
    lifetimeSignal = registerSignal("lifetime");

    int n = par("gateSize").intValue();
    lifetimeStats.resize(n);
    for (int i = 0; i < n; i++) {
        std::string name = "lifetime_user" + std::to_string(i);
        lifetimeVec.push_back(new cOutVector(name.c_str()));
        lifetimeStats[i].setName(name.c_str());
    }

    // --- clasele de prioritate: citim ponderile de la scheduler ---
    cModule *sch = getModuleByPath("^.scheduler");
    std::vector<int> w = cStringTokenizer(sch->par("weights").stringValue()).asIntVector();
    if (w.empty())
        w.assign(1, 1);
    std::vector<int> userW(n);
    for (int i = 0; i < n; i++)
        userW[i] = (i < (int)w.size()) ? w[i] : w.back();

    std::vector<int> distinctW = userW;       // ponderile diferite, crescator
    std::sort(distinctW.begin(), distinctW.end());
    distinctW.erase(std::unique(distinctW.begin(), distinctW.end()), distinctW.end());

    int k = distinctW.size();
    for (int c = 0; c < k; c++) {
        std::string nm;
        if (k == 3)
            nm = (c == 0) ? "LP" : (c == 1) ? "MP" : "HP";
        else if (k == 2)
            nm = (c == 0) ? "LP" : "HP";
        else
            nm = "W" + std::to_string(distinctW[c]);
        classNames.push_back(nm);
    }
    classStats.resize(k);
    userClass.resize(n);
    for (int i = 0; i < n; i++) {
        userClass[i] = std::find(distinctW.begin(), distinctW.end(), userW[i]) - distinctW.begin();
        EV << "user[" << i << "] W=" << userW[i] << " clasa " << classNames[userClass[i]] << endl;
    }
}

void Sink::handleMessage(cMessage *msg)
{
    simtime_t lifetime = simTime() - msg->getCreationTime();

    // aflam de la ce utilizator vine pachetul (indexul portii)
    int n = gateSize("rxPackets");
    for (int i = 0; i < n; i++) {
        if (msg->arrivedOn("rxPackets", i)) {
            lifetimeVec[i]->record(lifetime);
            lifetimeStats[i].collect(lifetime);
            classStats[userClass[i]].collect(lifetime);
        }
    }

    EV << "Received " << msg->getName() << " from user[" << msg->getArrivalGate()->getIndex()
       << "], lifetime: " << lifetime << "s" << endl;
    emit(lifetimeSignal, lifetime);

    // stergem mesajul, altfel memoria creste continuu
    delete msg;
}

void Sink::finish()
{
    // rezultate pe clase de prioritate: lifetimeMean_LP, lifetimeMean_MP, lifetimeMean_HP
    for (size_t c = 0; c < classStats.size(); c++) {
        cStdDev& s = classStats[c];
        recordScalar(("receivedPackets_" + classNames[c]).c_str(), s.getCount());
        if (s.getCount() > 0) {
            recordScalar(("lifetimeMean_" + classNames[c]).c_str(), s.getMean(), "s");
            recordScalar(("lifetimeMax_" + classNames[c]).c_str(), s.getMax(), "s");
        }
    }

    // rezultate pe fiecare utilizator, scrise in fisierul .sca
    double T = simTime().dbl();
    for (size_t i = 0; i < lifetimeStats.size(); i++) {
        std::string u = "user" + std::to_string(i);
        cStdDev& s = lifetimeStats[i];
        recordScalar(("receivedPackets_" + u).c_str(), s.getCount());
        recordScalar(("throughput_" + u).c_str(), T > 0 ? s.getCount() / T : 0, "packets/s");
        if (s.getCount() > 0) {
            recordScalar(("lifetimeMean_" + u).c_str(), s.getMean(), "s");
            recordScalar(("lifetimeMin_" + u).c_str(), s.getMin(), "s");
            recordScalar(("lifetimeMax_" + u).c_str(), s.getMax(), "s");
        }
    }
}
