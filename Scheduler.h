#ifndef __RADIOSCH_SCHEDULER_H_
#define __RADIOSCH_SCHEDULER_H_

#include <omnetpp.h>
#include <vector>
#include <string>

using namespace omnetpp;

/**
 * Scheduler periodic Weighted Round Robin (WRR).
 */
class Scheduler : public cSimpleModule
{
  public:
    Scheduler();
    virtual ~Scheduler();

  private:
    cMessage *selfMsg;            // mesajul periodic (ciclul de scheduling)
    int NrUsers;
    int NrOfChannels;             // B
    simtime_t period;             // Tc

    std::vector<int> W;           // ponderile W[i]
    std::vector<int> q;           // lungimile cozilor, aflate de la useri
    std::vector<int> NrBlocks;    // blocuri alocate in ciclul curent

    // stare WRR: de la ce user continuam si cat "credit" mai are din pondere
    int rrPointer;
    std::vector<int> credit;

    // statistici
    simsignal_t usedChannelsSignal;
    std::vector<long> totalBlocks; // total blocuri primite de fiecare user
    long nrCycles;                 // cate cicluri de scheduling au avut loc

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;

    void scheduleWRR();
};

#endif
