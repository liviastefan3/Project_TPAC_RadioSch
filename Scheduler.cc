#include "Scheduler.h"
#include <algorithm>

Define_Module(Scheduler);

Scheduler::Scheduler()
{
    selfMsg = nullptr;
}

Scheduler::~Scheduler()
{
    cancelAndDelete(selfMsg);
}

void Scheduler::initialize()
{
    NrUsers = par("gateSize").intValue();
    NrOfChannels = par("nrChannels").intValue();
    // ATENTIE: parametrul are @unit(ms); doubleValue() ar da 1 (ms), nu 0.001 (s)
    period = par("schedulingPeriod").doubleValueInUnit("s");

    q.assign(NrUsers, 0);
    NrBlocks.assign(NrUsers, 0);
    credit.assign(NrUsers, 0);
    totalBlocks.assign(NrUsers, 0);
    rrPointer = 0;
    nrCycles = 0;

    // citim ponderile din parametrul "weights", ex. "1 2 4"
    std::vector<int> w = cStringTokenizer(par("weights").stringValue()).asIntVector();
    if (w.empty())
        w.push_back(1);
    W.resize(NrUsers);
    for (int i = 0; i < NrUsers; i++) {
        W[i] = (i < (int)w.size()) ? w[i] : w.back();
        if (W[i] <= 0)
            throw cRuntimeError("Ponderea W[%d] trebuie sa fie un intreg pozitiv", i);
        EV << "W[" << i << "] = " << W[i] << endl;
    }

    usedChannelsSignal = registerSignal("usedChannels");

    selfMsg = new cMessage("selfMsg");
    scheduleAt(simTime(), selfMsg);
}

void Scheduler::handleMessage(cMessage *msg)
{
    // 1) informatie de la un user: lungimea cozii lui
    if (msg != selfMsg) {
        for (int i = 0; i < NrUsers; i++) {
            if (msg->arrivedOn("rxInfo", i)) {
                q[i] = (int)msg->par("ql_info").longValue();
                EV << "Update: q[" << i << "] = " << q[i] << endl;
            }
        }
        delete msg;
        return;
    }

    // 2) a venit momentul unui nou ciclu de scheduling
    nrCycles++;
    for (int i = 0; i < NrUsers; i++)
        NrBlocks[i] = 0;

    scheduleWRR();

    int used = 0;
    for (int i = 0; i < NrUsers; i++) {
        if (NrBlocks[i] > 0) {
            cMessage *cmd = new cMessage("cmd");
            cmd->addPar("nrBlocks") = (long)NrBlocks[i];
            send(cmd, "txScheduling", i);

            q[i] -= NrBlocks[i];   // coada va scadea cu atat (confirmarea vine prin qInfo)
            totalBlocks[i] += NrBlocks[i];
            used += NrBlocks[i];
            EV << "user[" << i << "] primeste " << NrBlocks[i] << " blocuri" << endl;
        }
    }
    emit(usedChannelsSignal, (long)used);

    scheduleAt(simTime() + period, selfMsg);
}

/*
 * Weighted Round Robin.
 *
 * Utilizatorii sunt parcursi circular. Cand ii vine randul, user-ul i poate
 * primi pana la W[i] blocuri (cat ii permite creditul, cat are in coada si cat
 * mai sunt canale libere). Daca canalele se termina in mijlocul "turei" unui
 * user, el isi pastreaza creditul ramas si incepe primul in ciclul urmator.
 * Astfel, pe termen lung, user-ul i primeste resurse in raportul W[i]/W[j]
 * fata de user-ul j (cand ambii au mereu date de trimis).
 * Daca mai raman canale si mai sunt date in cozi, se face inca o tura
 * (nu irosim canale radio).
 */
void Scheduler::scheduleWRR()
{
    int freeCh = NrOfChannels;

    while (freeCh > 0) {
        // mai are cineva date neservite?
        bool anyData = false;
        for (int i = 0; i < NrUsers; i++)
            if (q[i] - NrBlocks[i] > 0)
                anyData = true;
        if (!anyData)
            break;

        int i = rrPointer;
        int remaining = q[i] - NrBlocks[i];
        if (remaining <= 0) {
            // coada goala: user-ul pierde randul (si creditul ramas)
            credit[i] = 0;
            rrPointer = (rrPointer + 1) % NrUsers;
            continue;
        }
        if (credit[i] == 0)
            credit[i] = W[i];   // incepe o tura noua pentru acest user

        int give = std::min(credit[i], std::min(remaining, freeCh));
        NrBlocks[i] += give;
        credit[i] -= give;
        freeCh -= give;

        if (credit[i] == 0 || q[i] - NrBlocks[i] == 0) {
            credit[i] = 0;
            rrPointer = (rrPointer + 1) % NrUsers;   // trecem la urmatorul user
        }
        // altfel s-au terminat canalele: user-ul i continua in ciclul urmator
    }
}

void Scheduler::finish()
{
    // cate canale s-au dat in total si din cate erau disponibile (cicluri * B)
    long sum = 0;
    for (int i = 0; i < NrUsers; i++)
        sum += totalBlocks[i];
    double capacity = (double)nrCycles * NrOfChannels;
    recordScalar("cycles", nrCycles);
    recordScalar("channelsPerCycle", NrOfChannels);
    recordScalar("allocatedBlocksSum", sum);
    recordScalar("channelUsage", capacity > 0 ? sum / capacity : 0);
    for (int i = 0; i < NrUsers; i++) {
        recordScalar(("allocatedBlocks_user" + std::to_string(i)).c_str(), totalBlocks[i]);
        recordScalar(("weight_user" + std::to_string(i)).c_str(), W[i]);
    }
}
