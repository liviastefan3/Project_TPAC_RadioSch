#ifndef __RADIOSCH_MYQ_H_
#define __RADIOSCH_MYQ_H_

#include <omnetpp.h>

using namespace omnetpp;

/**
 * Coada unui utilizator: stocheaza pachetele si le trimite doar la comanda
 * scheduler-ului (cate nrBlocks pachete).
 */
class MyQ : public cSimpleModule
{
  protected:
    cQueue queue;
    simsignal_t qlenSignal;
    long sentToSink = 0;          // cate pachete au plecat spre sink

    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
    void sendQueueInfo();
};

#endif
