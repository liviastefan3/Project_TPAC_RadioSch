#ifndef __RADIOSCH_SINK_H_
#define __RADIOSCH_SINK_H_

#include <omnetpp.h>
#include <vector>
#include <string>

using namespace omnetpp;

/**
 * Colecteaza pachetele, calculeaza lifetime-ul (global si pe utilizator)
 * si sterge mesajele.
 */
class Sink : public cSimpleModule
{
  private:
    simsignal_t lifetimeSignal;               // statistica globala
    std::vector<cOutVector *> lifetimeVec;    // vector de lifetime pentru fiecare user
    std::vector<cStdDev> lifetimeStats;       // min/medie/max pentru fiecare user

    // clase de prioritate, dupa ponderea W[i] din scheduler
    // (3 ponderi diferite => LP = cea mai mica, MP, HP = cea mai mare)
    std::vector<int> userClass;               // clasa fiecarui user
    std::vector<std::string> classNames;      // ex. "LP", "MP", "HP"
    std::vector<cStdDev> classStats;          // lifetime pe fiecare clasa

  public:
    virtual ~Sink();

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;
};

#endif
