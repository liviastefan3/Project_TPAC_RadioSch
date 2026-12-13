#ifndef __RADIOSCH_SOURCE_H_
#define __RADIOSCH_SOURCE_H_

#include <omnetpp.h>

using namespace omnetpp;

/**
 * Generatorul unui utilizator. Genereaza periodic (exponential) pachete
 * si le trimite in coada utilizatorului.
 */
class Source : public cSimpleModule
{
  private:
    cMessage *sendMessageEvent;   // self-message refolosit la fiecare generare
    double sendingTime;           // timpul mediu intre generari (secunde)
    int nrPackets;
    int packetLength;
    simtime_t simDuration;
    long generated;               // cate pachete a generat sursa

  public:
    Source();
    virtual ~Source();

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
};

#endif
